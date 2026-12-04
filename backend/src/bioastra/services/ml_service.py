"""Pont direct vers le moteur d'évaluation santé entraîné (engine/temporal.py).

Importe `temporal.py` depuis `settings.ML_ENGINE_DIR`, charge le modèle gelé
`settings.ML_MODEL_PATH`, et exécute `temporal.assess(frame, model=model)` en process.
Propage aussi les colonnes de décision du moteur (protocole simulé + statut).
"""

import inspect
import json
import logging
import math
import sys
import threading
from pathlib import Path

import pandas as pd

from bioastra.core.config import settings

logger = logging.getLogger(__name__)

TARGETS = [
    "heart_rate_bpm",
    "hrv_rmssd_ms",
    "bp_systolic_mmhg",
    "bp_diastolic_mmhg",
    "spo2_pct",
    "core_temp_c",
]

_lock = threading.Lock()
_temporal = None
_model = None


def _load_engine():
    global _temporal
    if _temporal is not None:
        return _temporal

    with _lock:
        if _temporal is not None:
            return _temporal

        engine_dir = str(Path(settings.ML_ENGINE_DIR).resolve())
        if engine_dir not in sys.path:
            sys.path.insert(0, engine_dir)

        try:
            import temporal
        except ImportError as exc:
            raise RuntimeError(
                f"Impossible d'importer temporal.py depuis '{engine_dir}' (ML_ENGINE_DIR). "
                "Vérifiez que ce dossier existe et contient temporal.py ainsi que ses modules associés."
            ) from exc

        if hasattr(temporal, "TARGETS") and list(temporal.TARGETS) != TARGETS:
            raise RuntimeError(
                f"temporal.TARGETS ({list(temporal.TARGETS)}) != TARGETS attendus ({TARGETS})."
            )

        _temporal = temporal
        return _temporal


def _load_model():
    global _model
    if _model is not None:
        return _model

    with _lock:
        if _model is not None:
            return _model

        model_path = Path(settings.ML_MODEL_PATH).resolve()
        if not model_path.exists():
            raise RuntimeError(
                f"Modèle temporel introuvable : '{model_path}' (ML_MODEL_PATH). "
                "Générez temporal_model.json dans le dossier data/ avant de lancer l'évaluation."
            )

        model = json.loads(model_path.read_text(encoding="utf-8"))
        if model.get("decision_version") != 2 or "joint_limit" not in model:
            raise RuntimeError(
                f"Modèle temporel incompatible dans '{model_path}' "
                "(decision_version != 2 ou 'joint_limit' absent)."
            )

        _model = model
        return _model


def get_model():
    """Modèle gelé (ou None s'il est indisponible). Utilisé par le forecast."""
    try:
        return _load_model()
    except RuntimeError:
        return None


def _clean(value):
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _clean_text(value):
    """Texte propre ou None (gère None, NaN, chaînes vides)."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    text = str(value).strip()
    if not text or text.lower() in ("nan", "none", "null"):
        return None
    return text


def _insufficient(rows, reason=None):
    if reason:
        logger.error(reason)
    return [
        {
            "timestamp": row["timestamp_utc"],
            "crew_id": row["crew_id"],
            "triage": "Insufficient",
            "score": None,
            "drivers": [],
            "protocol_option": None,
            "protocol_status": None,
            "engine": "temporal_model_unavailable",
        }
        for row in rows
    ]


def _rows_to_frame(rows):
    frame = pd.DataFrame(rows)
    if "timestamp_utc" in frame.columns and "timestamp" not in frame.columns:
        frame = frame.rename(columns={"timestamp_utc": "timestamp"})
    return frame


def _normalize(record):
    drivers = []
    for rank in (1, 2):
        name = record.get(f"driver_{rank}")
        if name:
            drivers.append(
                {
                    "variable": name,
                    "signed_z": _clean(record.get(f"signed_evidence_{rank}")),
                }
            )

    timestamp = record["timestamp"]
    if hasattr(timestamp, "strftime"):
        timestamp = timestamp.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    return {
        "timestamp": timestamp,
        "crew_id": str(record["crew_id"]),
        "triage": str(record["triage"]),
        "score": _clean(record.get("score")),
        "drivers": drivers,
        # Décision du moteur (peut être None selon la version de temporal.py)
        "protocol_option": _clean_text(record.get("simulated_protocol_option")),
        "protocol_status": _clean_text(record.get("protocol_status")),
        "engine": "temporal_model",
    }


def _assess_kwargs(temporal, model, inventory):
    kwargs = {"model": model}
    if inventory is not None:
        try:
            if "inventory" in inspect.signature(temporal.assess).parameters:
                kwargs["inventory"] = inventory
        except (TypeError, ValueError):
            pass
    return kwargs


def assess_rows(rows, n_baseline=None, inventory=None):
    """Évalue une liste de lignes triées chronologiquement via engine/temporal.py.

    `inventory` (dict resource_id -> quantité) n'est transmis au moteur que si
    `temporal.assess` accepte un paramètre `inventory`.
    """
    if not rows:
        return []

    try:
        temporal = _load_engine()
        model = _load_model()
    except RuntimeError as exc:
        return _insufficient(rows, reason=str(exc))

    try:
        frame = _rows_to_frame(rows)
        out = temporal.assess(frame, **_assess_kwargs(temporal, model, inventory))
    except Exception as exc:
        return _insufficient(
            rows,
            reason=f"Échec de l'évaluation par temporal.assess : {exc}",
        )

    records = out.to_dict("records") if hasattr(out, "to_dict") else list(out)
    return [_normalize(record) for record in records]


def ml_status():
    engine_dir = str(Path(settings.ML_ENGINE_DIR).resolve())
    model_path = str(Path(settings.ML_MODEL_PATH).resolve())
    try:
        _load_engine()
        model = _load_model()
        return {
            "engine": "temporal_model",
            "loaded": True,
            "engine_dir": engine_dir,
            "model_path": model_path,
            "decision_version": model.get("decision_version"),
            "threshold": model.get("threshold"),
        }
    except RuntimeError as exc:
        return {
            "engine": "temporal_model",
            "loaded": False,
            "engine_dir": engine_dir,
            "model_path": model_path,
            "error": str(exc),
        }