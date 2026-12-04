"""État de l'équipage, historique médical/tendances et rapports quotidiens (pour la Terre)."""
from __future__ import annotations

import numpy as np

from app.services import alert_service, data_store, ml_service

VITAL_KEYS = ["heart_rate_bpm", "hrv_rmssd_ms", "bp_systolic_mmhg", "bp_diastolic_mmhg", "spo2_pct",
              "core_temp_c", "sleep_hours_last_24h", "exercise_min_last_24h", "cumulative_rad_msv"]


def _status_from(astro: dict, res: dict, open_alerts: int) -> dict:
    return {"crew_id": astro["crew_id"], "name": astro["name"], "role": astro["role"], "as_of_day": res["as_of_day"],
            "timestamp": res["timestamp"], "vitals": {k: res["vitals"].get(k) for k in VITAL_KEYS},
            "risk_score": res["risk_score"], "risk_level": res["risk_level"],
            "active_anomalies": [a["type"] for a in res["anomalies"]], "open_alerts": open_alerts,
            "cabin": res["cabin"], "model_source": res["source"]}


def list_status(as_of: float | None = None) -> list[dict]:
    counts = alert_service.open_counts()
    out = []
    for a in data_store.astronauts():
        res = ml_service.assess(a["crew_id"], as_of, with_forecast=False)
        if res:
            out.append(_status_from(a, res, counts.get(a["crew_id"], 0)))
    return out


def get_status(crew_id: str, as_of: float | None = None) -> dict | None:
    a = data_store.get_astronaut(crew_id)
    res = ml_service.assess(crew_id, as_of, with_forecast=False) if a else None
    return _status_from(a, res, alert_service.open_counts().get(crew_id, 0)) if res else None


def _mean(vals):
    v = [x for x in vals if x is not None]
    return round(sum(v) / len(v), 2) if v else None


def daily_summary(crew_id: str, day: int) -> dict | None:
    idx = data_store.biometrics_by_crew().get(crew_id)
    rows = [r for r in idx["rows"] if day <= r["mission_day"] < day + 1] if idx else []
    if not rows:
        return None
    end = min(day + 1.0, idx["days"][-1])
    peak = max((ml_service.assess(crew_id, day + q, with_forecast=False) or {"risk_score": 0})["risk_score"] for q in (0.25, 0.5, 0.75, 1.0) if day + q <= end + 1e-9)
    final = ml_service.assess(crew_id, end, with_forecast=False)
    return {
        "mission_day": day, "samples": len(rows),
        "mean_heart_rate_bpm": _mean(r["heart_rate_bpm"] for r in rows), "max_heart_rate_bpm": max(r["heart_rate_bpm"] for r in rows),
        "mean_hrv_rmssd_ms": _mean(r["hrv_rmssd_ms"] for r in rows),
        "mean_bp": f"{_mean(r['bp_systolic_mmhg'] for r in rows)}/{_mean(r['bp_diastolic_mmhg'] for r in rows)}",
        "mean_spo2_pct": _mean(r["spo2_pct"] for r in rows), "mean_core_temp_c": _mean(r["core_temp_c"] for r in rows),
        "max_core_temp_c": max(r["core_temp_c"] for r in rows),
        "sleep_hours_last_24h": rows[-1]["sleep_hours_last_24h"], "exercise_min_last_24h": rows[-1]["exercise_min_last_24h"],
        "radiation_dose_msv_day": round(rows[-1]["cumulative_rad_msv"] - rows[0]["cumulative_rad_msv"], 3),
        "cumulative_rad_msv": rows[-1]["cumulative_rad_msv"],
        "peak_risk_score": peak, "end_of_day_risk_level": final["risk_level"] if final else None,
    }


def history(crew_id: str, from_day: int = 0, to_day: int | None = None) -> dict | None:
    a = data_store.get_astronaut(crew_id)
    if not a:
        return None
    last = int(data_store.latest_mission_day())
    to_day = last if to_day is None else min(to_day, last)
    days = [d for d in (daily_summary(crew_id, d) for d in range(from_day, to_day + 1)) if d]
    trends = {}
    if len(days) >= 3:
        x = np.array([d["mission_day"] for d in days], dtype=float)
        for key, col in {"heart_rate": "mean_heart_rate_bpm", "hrv": "mean_hrv_rmssd_ms", "core_temp": "mean_core_temp_c",
                         "spo2": "mean_spo2_pct", "sleep": "sleep_hours_last_24h"}.items():
            y = np.array([d[col] if d[col] is not None else np.nan for d in days], dtype=float)
            ok = ~np.isnan(y)
            if ok.sum() >= 3:
                trends[f"{key}_slope_per_day"] = round(float(np.polyfit(x[ok], y[ok], 1)[0]), 4)
    alerts = alert_service.list_alerts(crew_id=crew_id, limit=500)
    return {"crew_id": crew_id, "name": a["name"], "from_day": from_day, "to_day": to_day, "daily": days,
            "trends": trends, "alerts": alerts}


def earth_daily_reports(day: int | None = None) -> dict:
    day = int(data_store.latest_mission_day()) if day is None else day
    reports = []
    for a in data_store.astronauts():
        s = daily_summary(a["crew_id"], day)
        if s:
            reports.append({"crew_id": a["crew_id"], "name": a["name"], "role": a["role"], **s})
    return {"mission_day": day, "reports": reports}
