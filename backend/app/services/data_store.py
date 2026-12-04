"""Accès aux données (fichiers JSON dans app/data) + import des données de test depuis les CSV.

Tant que la vraie base de données n'est pas livrée, ce module sert de "repository".
Quand la base arrivera, on remplacera uniquement les fonctions load()/save()/biometrics_by_crew().
"""
from __future__ import annotations

import bisect
import json
import threading
from pathlib import Path
from typing import Any

from app.core.config import DATA_DIR, SEED_DIR

_lock = threading.RLock()
_cache: dict[str, Any] = {}
_index: dict[str, Any] = {}


class DataNotLoaded(Exception):
    """Fichier de données absent : lancer l'import des données de test."""


def _path(name: str) -> Path:
    return DATA_DIR / f"{name}.json"


def load(name: str, default: Any = None) -> Any:
    with _lock:
        if name in _cache:
            return _cache[name]
        p = _path(name)
        if not p.exists():
            if default is not None:
                return default
            raise DataNotLoaded(f"{name}.json introuvable. Appelez POST /api/data/import-test.")
        data = json.loads(p.read_text(encoding="utf-8"))
        _cache[name] = data
        return data


def save(name: str, data: Any) -> None:
    with _lock:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = _path(name).with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tmp.replace(_path(name))
        _cache[name] = data


def invalidate() -> None:
    with _lock:
        _cache.clear()
        _index.clear()


# --------------------------------------------------------------------------- accès métier
def astronauts() -> list[dict]:
    return load("astronauts")


def get_astronaut(crew_id: str) -> dict | None:
    return next((a for a in astronauts() if a["crew_id"] == crew_id), None)


def biometrics_by_crew() -> dict[str, dict]:
    """{crew_id: {"rows": [...triées par mission_day...], "days": [mission_day,...]}}"""
    with _lock:
        if "bio" not in _index:
            out: dict[str, dict] = {}
            for r in load("biometrics"):
                out.setdefault(r["crew_id"], {"rows": []})["rows"].append(r)
            for v in out.values():
                v["rows"].sort(key=lambda r: r["mission_day"])
                v["days"] = [r["mission_day"] for r in v["rows"]]
            _index["bio"] = out
        return _index["bio"]


def cabin_index() -> dict:
    with _lock:
        if "cabin" not in _index:
            rows = sorted(load("cabin"), key=lambda r: r["mission_day"])
            _index["cabin"] = {"rows": rows, "days": [r["mission_day"] for r in rows]}
        return _index["cabin"]


def rows_between(index: dict, d0: float, d1: float) -> list[dict]:
    """Lignes avec d0 < mission_day <= d1."""
    days = index["days"]
    lo = bisect.bisect_right(days, d0)
    hi = bisect.bisect_right(days, d1)
    return index["rows"][lo:hi]


def latest_mission_day() -> float:
    return max(v["days"][-1] for v in biometrics_by_crew().values())


# --------------------------------------------------------------------------- import CSV -> JSON
ROLE_BY_PREFIX = {"Cmdr.": "Commander", "Dr.": "Doctor", "Eng.": "Engineer", "Spec.": "Specialist", "Bio.": "Biologist"}


def _parse_ts(series):
    """Timestamps hétérogènes du CSV : ISO 'Z', 'YYYY-MM-DD HH:MM[:SS]' et epoch en secondes."""
    import pandas as pd

    s = series.astype(str).str.strip()
    epoch = s.str.fullmatch(r"\d{9,11}")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns, UTC]")
    if epoch.any():
        out[epoch] = pd.to_datetime(s[epoch].astype("int64"), unit="s", utc=True)
    if (~epoch).any():
        out[~epoch] = pd.to_datetime(s[~epoch], format="mixed", utc=True)
    return out


def _records(df) -> list[dict]:
    return json.loads(df.to_json(orient="records"))  # NaN -> null


def import_from_files(biometrics_csv, cabin_csv, dtn_csv, countermeasures_json, reset_runtime: bool = True) -> dict:
    """Nettoie les CSV et (ré)génère tous les fichiers JSON de app/data. Retourne un rapport de qualité."""
    import pandas as pd

    report: dict[str, Any] = {}

    # ---- biométrie
    b = pd.read_csv(biometrics_csv)
    report["biometrics_rows_raw"] = len(b)
    t = _parse_ts(b["timestamp"])
    t0 = (t - pd.to_timedelta(b["mission_day"], unit="D")).median().round("5min")
    canonical = t0 + pd.to_timedelta(b["mission_day"], unit="D")
    report["mission_start_utc"] = t0.isoformat()
    report["biometrics_timestamp_mismatch_gt_10min"] = int(((t - canonical).abs() > pd.Timedelta(minutes=10)).sum())
    b["timestamp"] = canonical.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    b = b.sort_values(["crew_id", "mission_day"]).drop_duplicates(["crew_id", "mission_day"])
    report["biometrics_rows_clean"] = len(b)
    report["biometrics_missing_values"] = {k: int(v) for k, v in b.isna().sum().items() if v}
    report["heart_rate_spikes_gt_120"] = int((b["heart_rate_bpm"] > 120).sum())

    # ---- astronautes
    crew = b.drop_duplicates("crew_id")[["crew_id", "crew_name"]]
    astronauts_list = [
        {
            "crew_id": r.crew_id,
            "name": r.crew_name,
            "role": next((v for k, v in ROLE_BY_PREFIX.items() if r.crew_name.startswith(k)), "Crew"),
        }
        for r in crew.itertuples()
    ]

    # ---- cabine
    c = pd.read_csv(cabin_csv)
    c["timestamp"] = (t0 + pd.to_timedelta(c["mission_day"], unit="D")).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    c = c.sort_values("mission_day").drop_duplicates("mission_day")
    report["cabin_rows"] = len(c)

    # ---- journal DTN historique
    d = pd.read_csv(dtn_csv)
    d["created_t"] = (_parse_ts(d["created_utc"]) - t0).dt.total_seconds()
    report["dtn_rows"] = len(d)

    # ---- inventaire / contre-mesures / profils DTN
    cm = json.loads(Path(countermeasures_json).read_text(encoding="utf-8"))
    inventory = {
        "disclaimer": cm["disclaimer"],
        "permitted_countermeasures": cm["permitted_countermeasures"],
        "shipboard_inventory": dict(cm["shipboard_inventory"]),
        "initial_inventory": dict(cm["shipboard_inventory"]),
        "dtn_mission_profiles": cm["dtn_mission_profiles"],
        "consumption_log": [],
    }

    with _lock:
        save("astronauts", astronauts_list)
        save("biometrics", _records(b))
        save("cabin", _records(c))
        save("dtn_log", _records(d))
        save("inventory", inventory)
        if reset_runtime or not _path("alerts").exists():
            save("alerts", [])
            save("dtn_state", {"now": 0.0, "schedule": [[0.0, "MARS_22M"]], "packets": [], "next_id": 200000})
        _index.clear()
    report["astronauts"] = [a["crew_id"] for a in astronauts_list]
    report["mission_days"] = [float(b["mission_day"].min()), float(b["mission_day"].max())]
    return report


def import_default_seed(reset_runtime: bool = True) -> dict:
    return import_from_files(
        SEED_DIR / "crew_biometrics_30240.csv",
        SEED_DIR / "cabin_environment_6048.csv",
        SEED_DIR / "dtn_historical_packet_log_5500.csv",
        SEED_DIR / "countermeasures_inventory_and_links.json",
        reset_runtime,
    )
