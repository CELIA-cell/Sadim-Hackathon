"""ML integration: remote ML service first, local fallback otherwise."""
import logging
import math
import time
import warnings

import httpx
import numpy as np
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

# +1: an increase is adverse, -1: a decrease is adverse.
DIRECTION = np.array([1.0, -1.0, 1.0, 1.0, -1.0, 1.0])

# Floors on residual noise (half of the ridge-model residual scales).
NOISE_FLOOR = np.array([6.96, 3.17, 2.88, 1.56, 0.16, 0.073]) * 0.5

ADVISORY_THRESHOLD = 1.4
CRITICAL_THRESHOLD = 2.86
FAMILY_MIN = 1.2          # a sensor family counts as "deviating" above this
MIN_FAMILIES = 2          # independent families required to raise an alert
CONFIRM_STEPS = 3
MIN_BASELINE_ROWS = 288   # one day at 5-minute sampling

REMOTE_RETRY_SECONDS = 30
_remote_retry_at = 0.0


def _clean(value):
    if value is None:
        return None
    value = float(value)
    return value if math.isfinite(value) else None


# ---------------------------------------------------------------------
# Remote ML service
# ---------------------------------------------------------------------

def _call_remote(rows):
    global _remote_retry_at

    if time.monotonic() < _remote_retry_at:
        return None

    try:
        response = httpx.post(
            f"{settings.ML_SERVICE_URL}/assess",
            json={"rows": rows},
            timeout=httpx.Timeout(10.0, connect=1.0),
        )
        response.raise_for_status()
        results = response.json().get("results")

        if not isinstance(results, list) or len(results) != len(rows):
            logger.warning("ML service returned an unexpected payload")
            _remote_retry_at = time.monotonic() + REMOTE_RETRY_SECONDS
            return None

        return results

    except Exception as exc:
        logger.info("ML service unavailable, using local fallback: %s", exc)
        _remote_retry_at = time.monotonic() + REMOTE_RETRY_SECONDS
        return None


def _normalize_remote(item, row):
    drivers = []

    for rank in (1, 2):
        name = item.get(f"driver_{rank}")
        if name:
            drivers.append({
                "variable": name,
                "signed_z": _clean(item.get(f"signed_evidence_{rank}")),
            })

    return {
        "timestamp": item.get("timestamp", row["timestamp_utc"]),
        "crew_id": item.get("crew_id", row["crew_id"]),
        "triage": item.get("triage", "Insufficient"),
        "score": _clean(item.get("score")),
        "drivers": drivers,
        "engine": "ml_service",
    }


# ---------------------------------------------------------------------
# Local fallback engine
# ---------------------------------------------------------------------

def _insufficient(rows):
    return [{
        "timestamp": row["timestamp_utc"],
        "crew_id": row["crew_id"],
        "triage": "Insufficient",
        "score": None,
        "drivers": [],
        "engine": "local_fallback",
    } for row in rows]


def _assess_local(rows, n_baseline):
    n = len(rows)
    n_baseline = n - 24 if n_baseline is None else n_baseline

    if n_baseline < MIN_BASELINE_ROWS:
        return _insufficient(rows)

    df = pd.DataFrame(rows)
    stamps = pd.to_datetime(df["timestamp_utc"], utc=True, errors="coerce")
    values = df[TARGETS].apply(pd.to_numeric, errors="coerce")
    hours = stamps.dt.hour.to_numpy()

    # Expected value = personal median for that hour of day (baseline only).
    base = values.iloc[:n_baseline].copy()
    base["hour"] = hours[:n_baseline]
    medians = base.groupby("hour")[TARGETS].median()
    expected = medians.reindex(hours).to_numpy()

    residual = values.to_numpy() - expected
    base_residual = residual[:n_baseline]

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        centre = np.nanmedian(base_residual, axis=0)
        sd = np.nanmedian(np.abs(base_residual - centre), axis=0) * 1.4826

    sd = np.where(np.isfinite(sd), np.maximum(sd, NOISE_FLOOR), NOISE_FLOOR)

    z = np.clip(residual / sd, -12, 12)
    smooth = pd.DataFrame(z).rolling(12, min_periods=6).mean().to_numpy()

    finite = np.isfinite(smooth)
    count = finite.sum(axis=1)
    squares = np.where(finite, smooth ** 2, 0.0)
    score = np.sqrt(squares.sum(axis=1) / np.maximum(count, 1))

    # --- Context evidence: low sleep or high radiation boosts the score ---
    sleep = pd.to_numeric(df["sleep_hours_last_24h"], errors="coerce")
    radiation = pd.to_numeric(df["ambient_radiation_usv_hr"], errors="coerce")

    sleep_base = sleep.iloc[:n_baseline]
    sleep_sd = max(float(sleep_base.std() or 0.0), 0.3)
    sleep_dev = ((sleep_base.mean() - sleep) / sleep_sd).clip(lower=0)

    rad_median = float(radiation.iloc[:n_baseline].median() or 0.0)
    if rad_median > 0:
        rad_dev = ((radiation / rad_median - 1.0) / 0.5).clip(lower=0)
    else:
        rad_dev = pd.Series(0.0, index=df.index)

    context = (
        pd.concat([sleep_dev, rad_dev], axis=1).max(axis=1)
        .rolling(12, min_periods=1).mean().fillna(0.0).to_numpy()
    )
    score = score * (1.0 + 0.2 * np.minimum(context, 2.0))

    score[count < 4] = np.nan

    # --- Corroboration: >= MIN_FAMILIES independent sensor families ---
    adverse_abs = np.abs(np.nan_to_num(smooth))
    families = np.column_stack([
        adverse_abs[:, [0, 1]].max(axis=1),   # cardiac (HR, HRV)
        adverse_abs[:, [2, 3]].max(axis=1),   # blood pressure
        adverse_abs[:, 4],                    # SpO2
        adverse_abs[:, 5],                    # temperature
    ])
    corroborated = (families >= FAMILY_MIN).sum(axis=1) >= MIN_FAMILIES

    raw = np.where(
        np.isfinite(score),
        np.where(score >= CRITICAL_THRESHOLD, 2,
                 np.where(score >= ADVISORY_THRESHOLD, 1, 0)),
        -1,
    )
    raw = np.where((raw > 0) & ~corroborated, 0, raw)

    # A level must hold for CONFIRM_STEPS consecutive samples.
    level = (
        pd.Series(raw)
        .rolling(CONFIRM_STEPS, min_periods=CONFIRM_STEPS)
        .min()
        .fillna(-1)
        .astype(int)
        .to_numpy()
    )

    labels = {-1: "Insufficient", 0: "Nominal", 1: "Advisory", 2: "Critical"}
    adverse = np.nan_to_num(smooth) * DIRECTION
    order = np.argsort(-np.abs(adverse), axis=1)[:, :2]

    results = []
    for i, row in enumerate(rows):
        drivers = []
        if level[i] >= 0 and count[i] >= 4:
            for j in order[i]:
                drivers.append({
                    "variable": TARGETS[j],
                    "signed_z": round(float(adverse[i, j]), 3),
                })

        results.append({
            "timestamp": row["timestamp_utc"],
            "crew_id": row["crew_id"],
            "triage": labels[int(level[i])],
            "score": _clean(score[i]),
            "drivers": drivers,
            "engine": "local_fallback",
        })

    return results


# ---------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------

def assess_rows(rows, n_baseline=None, use_remote=True):
    """One normalized result per input row (rows sorted oldest -> newest).

    n_baseline: number of leading rows treated as the clean personal
    baseline by the local fallback (default: everything but the last 2 h).
    """

    if not rows:
        return []

    if use_remote:
        remote = _call_remote(rows)
        if remote is not None:
            return [_normalize_remote(item, row)
                    for item, row in zip(remote, rows)]

    return _assess_local(rows, n_baseline)


def ml_status():
    try:
        response = httpx.get(
            f"{settings.ML_SERVICE_URL}/health",
            timeout=httpx.Timeout(2.0, connect=1.0),
        )
        response.raise_for_status()
        return {"remote_available": True, "url": settings.ML_SERVICE_URL}
    except Exception:
        return {
            "remote_available": False,
            "url": settings.ML_SERVICE_URL,
            "fallback": "local_fallback",
        }