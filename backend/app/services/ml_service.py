"""Évaluation du risque, détection d'anomalies et prévision 48 h.

Chaîne : service ML distant (ml_client) -> sinon modèle local de secours (règles + tendance).
Le modèle local est volontairement simple et explicable ; il sert aussi de référence à l'équipe ML.
"""
from __future__ import annotations

import math

import numpy as np

from app.core.config import settings
from app.integrations import ml_client
from app.services import health_service as hs

W = settings.RISK_WEIGHTS


def risk_level(score: float) -> str:
    return "LOW" if score < 25 else "MODERATE" if score < 50 else "HIGH" if score < 75 else "CRITICAL"


def _rad_z(rate_usv_h: float | None) -> float:
    return 0.0 if rate_usv_h is None else max(0.0, (rate_usv_h - 20.0) / 15.0)


def risk_from_z(z: dict, rad_rate: float | None) -> float:
    s = 0.0
    for sig in ("hr", "hrv", "temp", "spo2", "bp", "sleep"):
        zi = z.get(sig)
        if zi is not None:
            s += W[sig] * max(0.0, zi - 1.0)
    s += W["rad"] * max(0.0, _rad_z(rad_rate) - 1.0)
    return round(100.0 * (1.0 - math.exp(-s / 5.0)), 1)


def detect(vitals: dict, z: dict, cabin: dict) -> list[dict]:
    """Règles de détection -> anomalies typées avec les `indication` du JSON des contre-mesures."""
    thr = settings.Z_ALERT
    zs = {k: v for k, v in z.items() if v is not None}
    abnormal = [k for k in ("hr", "hrv", "temp", "spo2", "bp") if zs.get(k, 0) >= thr]
    temp = vitals.get("core_temp_c") or 0.0
    out: list[dict] = []

    def add(kind, sev, conf, signals, text):
        out.append({"type": kind, "severity": sev, "confidence": round(conf, 2), "signals": signals, "explanation": text})

    sig_view = {k: round(v, 2) for k, v in zs.items()}
    multivariate = len(abnormal) >= 4 or (temp >= 37.8 and len(abnormal) >= 3)
    if multivariate:
        add("Critical_Multivariate_Drift", "CRITICAL", min(0.99, 0.6 + 0.08 * len(abnormal)), sig_view,
            f"{len(abnormal)} signaux simultanément hors de la ligne de base personnelle ({', '.join(abnormal)}).")
    else:
        if zs.get("temp", 0) >= thr or temp >= settings.FEVER_C:
            sev = "HIGH" if (temp >= 37.8 or zs.get("temp", 0) >= 5) else "MEDIUM"
            add("Systemic_Fatigue_Or_Early_Inflammation", sev, min(0.95, 0.55 + 0.07 * zs.get("temp", 0)), sig_view,
                f"Température centrale {temp:.2f} °C, {zs.get('temp', 0):.1f} écarts-types au-dessus de la normale de cette heure.")
        elif zs.get("hr", 0) >= thr and zs.get("hrv", 0) >= thr:
            add("Autonomic_Dehydration_Drift", "MEDIUM", min(0.9, 0.5 + 0.06 * (zs["hr"] + zs["hrv"])), sig_view,
                "FC en hausse et HRV en baisse sans fièvre : dérive autonome compatible avec une déshydratation.")
    sleep = vitals.get("sleep_hours_last_24h")
    if sleep is not None and sleep < settings.SLEEP_DEBT_H:
        add("Circadian_Sleep_Debt", "HIGH" if sleep < 5.5 else "MEDIUM", min(0.95, 0.6 + 0.1 * (settings.SLEEP_DEBT_H - sleep)),
            {"sleep_hours_last_24h": sleep}, f"Seulement {sleep:.1f} h de sommeil sur 24 h (seuil {settings.SLEEP_DEBT_H} h).")
    rad = cabin.get("radiation_usv_hr")
    if rad is not None and rad >= settings.RADIATION_ALERT_USV_H:
        add("Elevated_Radiation_Exposure", "HIGH" if rad >= settings.RADIATION_HIGH_USV_H else "MEDIUM",
            min(0.97, 0.6 + rad / 300), {"ambient_radiation_usv_hr": rad},
            f"Rayonnement cabine à {rad:.0f} µSv/h (normale ~19 µSv/h).")
    return out


def forecast_local(crew_id: str, as_of: float, current_z: dict, rad_rate: float | None, hist: list[dict]) -> list[dict]:
    """Prévision 48 h : tendance linéaire amortie des z-scores sur 24 h, puis score de risque projeté."""
    steps = [6, 12, 18, 24, 30, 36, 42, 48]
    slopes: dict[str, float] = {}
    resid: dict[str, float] = {}
    t = np.arange(len(hist), dtype=float)
    for sig in ("hr", "hrv", "temp", "spo2", "bp"):
        y = np.array([h["z"][sig] if h["z"][sig] is not None else np.nan for h in hist], dtype=float)
        ok = ~np.isnan(y)
        if ok.sum() >= 6:
            slope, icpt = np.polyfit(t[ok], y[ok], 1)
            slopes[sig] = float(slope)
            resid[sig] = float(np.std(y[ok] - (slope * t[ok] + icpt)))
        else:
            slopes[sig], resid[sig] = 0.0, 0.5
    out = []
    for h in steps:
        damp = 24.0 * (1.0 - math.exp(-h / 24.0))  # tendance amortie
        zp = dict(current_z)
        for sig in slopes:
            if current_z.get(sig) is not None:
                zp[sig] = current_z[sig] + slopes[sig] * damp
        centre = risk_from_z(zp, rad_rate)
        unc = sum(resid.values()) / len(resid) * math.sqrt(h / 6.0)
        zlo = {k: (v - unc if v is not None and k != "sleep" else v) for k, v in zp.items()}
        zhi = {k: (v + unc if v is not None and k != "sleep" else v) for k, v in zp.items()}
        out.append({"hours_ahead": h, "risk_score": centre, "lower": risk_from_z(zlo, rad_rate), "upper": risk_from_z(zhi, rad_rate)})
    return out


def assess(crew_id: str, as_of: float | None = None, with_forecast: bool = True) -> dict | None:
    snap = hs.snapshot(crew_id, as_of)
    if snap is None:
        return None
    hist = hs.z_series(crew_id, snap["as_of_day"], 24) if with_forecast else []
    remote = ml_client.predict({"crew_id": crew_id, "as_of_day": snap["as_of_day"], "current": snap, "history_24h": hist})
    if remote:
        return {
            "crew_id": crew_id, "as_of_day": snap["as_of_day"], "timestamp": snap["timestamp"], "source": "ml_service",
            "model_version": remote.get("model_version", "unknown"),
            "risk_score": remote["risk_score"], "risk_level": remote.get("risk_level") or risk_level(remote["risk_score"]),
            "anomalies": remote["anomalies"], "forecast": remote.get("forecast") or [],
            "vitals": snap["vitals"], "z": snap["z"], "cabin": snap["cabin"],
        }
    score = risk_from_z(snap["z"], snap["cabin"]["radiation_usv_hr"])
    return {
        "crew_id": crew_id, "as_of_day": snap["as_of_day"], "timestamp": snap["timestamp"], "source": "local_baseline",
        "model_version": "local-rules-1.0",
        "risk_score": score, "risk_level": risk_level(score),
        "anomalies": detect(snap["vitals"], snap["z"], snap["cabin"]),
        "forecast": forecast_local(crew_id, snap["as_of_day"], snap["z"], snap["cabin"]["radiation_usv_hr"], hist) if with_forecast and hist else [],
        "vitals": snap["vitals"], "z": snap["z"], "cabin": snap["cabin"],
    }
