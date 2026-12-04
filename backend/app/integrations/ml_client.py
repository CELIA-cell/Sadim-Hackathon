"""Client HTTP vers le service ML (équipe ML / détection).

Contrat attendu (POST {ML_SERVICE_URL}/predict) :
  Requête  : {"crew_id", "as_of_day", "current": {vitals..., "z": {...}, "cabin": {...}},
              "history_24h": [snapshot horaire, ...]}
  Réponse  : {"model_version": str,
              "risk_score": 0-100,
              "risk_level": "LOW|MODERATE|HIGH|CRITICAL",
              "anomalies": [{"type": "<indication du JSON contre-mesures>", "severity": "LOW|MEDIUM|HIGH|CRITICAL",
                             "confidence": 0-1, "signals": {...}, "explanation": str}],
              "forecast": [{"hours_ahead": 6, "risk_score": float, "lower": float, "upper": float}, ... jusqu'à 48]}
Les valeurs de "type" doivent être l'une de : Circadian_Sleep_Debt, Autonomic_Dehydration_Drift,
Systemic_Fatigue_Or_Early_Inflammation, Elevated_Radiation_Exposure, Critical_Multivariate_Drift.
Si ML_SERVICE_URL est vide ou si l'appel échoue, le backend bascule sur le modèle local (ml_service).
"""
from __future__ import annotations

import json
import logging
import urllib.request

from app.core.config import settings

log = logging.getLogger("ml_client")


def is_configured() -> bool:
    return bool(settings.ML_SERVICE_URL)


def predict(payload: dict) -> dict | None:
    if not is_configured():
        return None
    try:
        req = urllib.request.Request(
            f"{settings.ML_SERVICE_URL}/predict",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=settings.ML_TIMEOUT_SEC) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "risk_score" not in data or "anomalies" not in data:
            log.warning("Réponse ML incomplète, repli sur le modèle local")
            return None
        return data
    except Exception as exc:  # réseau, timeout, JSON invalide...
        log.warning("Service ML indisponible (%s), repli sur le modèle local", exc)
        return None
