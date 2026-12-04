"""Traitement du signal biométrique : ligne de base personnelle, fenêtres, z-scores.

Principe : les constantes vitales ont un rythme circadien marqué (FC 54-65 bpm sur 24 h, température
36.4-36.8 °C). On compare donc chaque fenêtre d'1 h à la ligne de base de LA MÊME HEURE du jour, pour le
MÊME astronaute, calculée sur les premiers jours de mission (médiane + MAD robuste).
Les z-scores sont orientés : positif = "pire" (FC haute, HRV basse, température haute, SpO2 basse...).
"""
from __future__ import annotations

import statistics
from functools import lru_cache

from app.core.config import settings
from app.services import data_store

SIGNALS = {
    "hr": "heart_rate_bpm",
    "hrv": "hrv_rmssd_ms",
    "temp": "core_temp_c",
    "spo2": "spo2_pct",
    "bp": "bp_systolic_mmhg",
}
DIRECTION = {"hr": 1, "hrv": -1, "temp": 1, "spo2": -1, "bp": 1}


def _clean(values):
    return [v for v in values if v is not None]


def _median(values, default=None):
    v = _clean(values)
    return statistics.median(v) if v else default


def _mad(values, med):
    v = _clean(values)
    return statistics.median([abs(x - med) for x in v]) * 1.4826 if v else 0.0


def hour_of_day(mission_day: float) -> int:
    return int((mission_day % 1.0) * 24) % 24


def clear_cache() -> None:
    _baseline.cache_clear()


@lru_cache(maxsize=32)
def _baseline(crew_id: str) -> dict:
    rows = [r for r in data_store.biometrics_by_crew()[crew_id]["rows"] if r["mission_day"] <= settings.BASELINE_DAYS]
    by_hod: dict[int, dict] = {}
    for hod in range(24):
        sub = [r for r in rows if hour_of_day(r["mission_day"]) == hod]
        by_hod[hod] = {}
        for sig, col in SIGNALS.items():
            vals = [r[col] for r in sub]
            med = _median(vals, 0.0)
            by_hod[hod][sig] = (med, max(_mad(vals, med), settings.SIGNAL_FLOORS[sig]))
    sleep_med = _median([r["sleep_hours_last_24h"] for r in rows], 7.5)
    return {"by_hod": by_hod, "sleep_median": sleep_med}


def baseline(crew_id: str) -> dict:
    return _baseline(crew_id)


def cabin_at(as_of: float, hours: float | None = None) -> dict:
    hours = hours or settings.WINDOW_HOURS
    rows = data_store.rows_between(data_store.cabin_index(), as_of - hours / 24, as_of)
    if not rows:
        return {"radiation_usv_hr": None, "co2_ppm": None, "cabin_temp_c": None, "cabin_pressure_kpa": None, "lighting_mode": None}
    return {
        "radiation_usv_hr": _median([r["ambient_radiation_usv_hr"] for r in rows]),
        "co2_ppm": _median([r["co2_ppm"] for r in rows]),
        "cabin_temp_c": _median([r["cabin_temp_c"] for r in rows]),
        "cabin_pressure_kpa": _median([r["cabin_pressure_kpa"] for r in rows]),
        "lighting_mode": rows[-1]["lighting_mode"],
    }


def snapshot(crew_id: str, as_of: float | None = None, hours: float | None = None) -> dict | None:
    """Photo de l'état d'un astronaute à l'instant `as_of` (jour de mission, défaut = dernier relevé)."""
    hours = hours or settings.WINDOW_HOURS
    idx = data_store.biometrics_by_crew().get(crew_id)
    if idx is None:
        return None
    as_of = data_store.latest_mission_day() if as_of is None else min(as_of, idx["days"][-1])
    rows = data_store.rows_between(idx, as_of - hours / 24, as_of)
    if not rows:
        return None
    base = _baseline(crew_id)
    hod = hour_of_day(as_of - 0.5 * hours / 24)
    vitals, z = {}, {}
    for sig, col in SIGNALS.items():
        v = _median([r[col] for r in rows])
        vitals[col] = v
        med, scale = base["by_hod"][hod][sig]
        z[sig] = None if v is None else DIRECTION[sig] * (v - med) / scale
    last = rows[-1]
    vitals["bp_diastolic_mmhg"] = _median([r["bp_diastolic_mmhg"] for r in rows])
    vitals["sleep_hours_last_24h"] = last["sleep_hours_last_24h"]
    vitals["exercise_min_last_24h"] = last["exercise_min_last_24h"]
    vitals["cumulative_rad_msv"] = last["cumulative_rad_msv"]
    z["sleep"] = (base["sleep_median"] - last["sleep_hours_last_24h"]) / 0.5
    return {
        "crew_id": crew_id,
        "as_of_day": round(as_of, 4),
        "timestamp": last["timestamp"],
        "hod": hod,
        "n_samples": len(rows),
        "vitals": vitals,
        "z": z,
        "cabin": cabin_at(as_of, hours),
    }


def z_series(crew_id: str, as_of: float, hours_back: int = 24) -> list[dict]:
    """Snapshots horaires sur les `hours_back` dernières heures (pour tendances / prévision)."""
    out = []
    for k in range(hours_back, -1, -1):
        s = snapshot(crew_id, as_of - k / 24)
        if s:
            out.append(s)
    return out


def z_from_vitals(crew_id: str, vitals: dict, hod: int) -> dict:
    """Recalcule les z-scores à partir de constantes (utilisé par les simulations de scénarios)."""
    base = _baseline(crew_id)
    z = {}
    for sig, col in SIGNALS.items():
        v = vitals.get(col)
        med, scale = base["by_hod"][hod][sig]
        z[sig] = None if v is None else DIRECTION[sig] * (v - med) / scale
    z["sleep"] = (base["sleep_median"] - vitals["sleep_hours_last_24h"]) / 0.5
    return z
