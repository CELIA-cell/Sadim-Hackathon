import logging
import math

import numpy as np
import pandas as pd

from bioastra.repositories import (
    crew_repository,
    health_repository,
    inventory_repository,
    mission_config_repository,
)
from bioastra.services import ml_service

logger = logging.getLogger(__name__)


DISCLAIMER = "SIMULATED MISSION DECISION-SUPPORT ONLY - NOT FOR REAL CLINICAL USE."

# Lookup tables copied from the fitted temporal model (score bins -> probability
# that a scenario is active at t+h). Replace with the ML service output when available.
FORECAST_EDGES = [0.7704375297803265, 1.5141699751802733,
                  3.3948301288761984, 6.311076100405722]
FORECAST_PROBABILITIES = {
    "6":  [0.0559, 0.1472, 0.5843, 0.9995, 0.9997],
    "12": [0.0603, 0.1440, 0.5727, 0.9995, 0.9997],
    "24": [0.0682, 0.1374, 0.5567, 0.9995, 0.9997],
    "48": [0.1047, 0.1389, 0.4068, 0.7034, 0.8211],
}
NEW_SCENARIO_48H_BASE_RATE = 0.0738


def _to_float(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


# ---------------------------------------------------------------------
# Countermeasure decision (human validates; nothing is applied here)
# ---------------------------------------------------------------------

def classify_indication(triage, drivers, latest, history):
    """Heuristique de REPLI, utilisée seulement si le moteur ne propose rien."""
    base = pd.DataFrame(history[:-24] if len(history) > 48 else history)

    radiation_now = _to_float(latest.get("ambient_radiation_usv_hr"))
    radiation = pd.to_numeric(
        base["ambient_radiation_usv_hr"], errors="coerce"
    ).dropna()

    if (radiation_now is not None and len(radiation)
            and radiation_now > radiation.quantile(0.95) * 1.5):
        return "Elevated_Radiation_Exposure"

    sleep_now = _to_float(latest.get("sleep_hours_last_24h"))
    sleep = pd.to_numeric(base["sleep_hours_last_24h"], errors="coerce").dropna()

    if (sleep_now is not None and len(sleep) > 1
            and sleep_now < sleep.mean() - 1.5 * sleep.std()):
        return "Circadian_Sleep_Debt"

    strong = [d for d in drivers
              if d.get("signed_z") is not None and abs(d["signed_z"]) >= 2.0]

    if triage == "Critical" and len(strong) >= 2:
        return "Critical_Multivariate_Drift"

    names = {d["variable"] for d in drivers}

    if "core_temp_c" in names:
        return "Systemic_Fatigue_Or_Early_Inflammation"

    return "Autonomic_Dehydration_Drift"


def _resolve_protocol(option, protocols):
    """Relie l'option du moteur (action_id, nom ou indication) à une ligne
    de la table countermeasures."""
    if isinstance(option, dict):
        candidates = [option.get("action_id"), option.get("name"),
                      option.get("indication")]
    else:
        candidates = [option]

    wanted = {str(c).strip().lower() for c in candidates if c}
    if not wanted:
        return None

    for protocol in protocols:
        keys = {
            str(protocol["action_id"]).lower(),
            str(protocol["name"]).lower(),
            str(protocol["indication"]).lower(),
        }
        if keys & wanted:
            return protocol
    return None


def build_decision(triage, drivers, latest, history, inventory=None,
                   engine_option=None):
    """Décision de contre-mesure (l'humain valide, rien n'est appliqué ici).

    Priorité : protocole proposé par le moteur (temporal.assess). Repli :
    heuristique classify_indication. Le stock est toujours vérifié ici
    (SQLite, ou inventory_override en simulation).
    """
    if triage not in ("Advisory", "Critical"):
        return None

    protocols = mission_config_repository.get_all_countermeasures()

    if inventory is None:
        inventory = {
            item["resource_id"]: item["available_quantity"]
            for item in inventory_repository.get_all_inventory()
        }

    protocol = None
    source = "heuristic_fallback"

    if engine_option:
        protocol = _resolve_protocol(engine_option, protocols)
        if protocol is not None:
            source = "engine"
        else:
            logger.warning(
                "Option moteur '%s' absente de la table countermeasures : "
                "repli sur l'heuristique.", engine_option)

    if protocol is None:
        indication = classify_indication(triage, drivers, latest, history)
        protocol = next(
            (p for p in protocols if p["indication"] == indication), None)
        if protocol is None:
            return {"indication": indication, "action_id": None,
                    "status": "commander_review", "decision_source": source}

    resource = protocol["required_resource"]
    enough = resource is None or inventory.get(resource, 0) >= protocol["units_per_use"]

    return {
        "indication": protocol["indication"],
        "action_id": protocol["action_id"],
        "name": protocol["name"],
        "required_resource": resource,
        "units_per_use": protocol["units_per_use"],
        "status": "available_for_review" if enough else "insufficient_stock",
        "decision_source": source,
    }


# ---------------------------------------------------------------------
# Assessment
# ---------------------------------------------------------------------

def assess_crew(crew_id, history_limit=1000):
    crew = crew_repository.get_crew_by_id(crew_id)
    if crew is None:
        return None

    rows = health_repository.get_joined_history(crew_id, history_limit)
    if not rows:
        return {"crew_id": crew_id, "crew_name": crew["crew_name"],
                "triage": "Insufficient", "score": None, "drivers": [],
                "engine": None, "timestamp": None, "decision": None,
                "disclaimer": DISCLAIMER}

    inventory = {
        item["resource_id"]: item["available_quantity"]
        for item in inventory_repository.get_all_inventory()
    }

    results = ml_service.assess_rows(rows, inventory=inventory)
    latest = results[-1]
    decision = build_decision(
        latest["triage"], latest["drivers"], rows[-1], rows,
        inventory=inventory,
        engine_option=latest.get("protocol_option"),
    )

    return {
        "crew_id": crew_id,
        "crew_name": crew["crew_name"],
        "timestamp": latest["timestamp"],
        "triage": latest["triage"],
        "score": latest["score"],
        "drivers": latest["drivers"],
        "engine": latest["engine"],
        "decision": decision,
        "disclaimer": DISCLAIMER,
    }


def assess_all():
    assessments = []
    for crew_id in health_repository.get_crew_ids():
        item = assess_crew(crew_id)
        if item is not None:
            assessments.append(item)

    counts = {"Nominal": 0, "Advisory": 0, "Critical": 0, "Insufficient": 0}
    for item in assessments:
        counts[item["triage"]] = counts.get(item["triage"], 0) + 1

    return {"total_crew": len(assessments), "summary": counts,
            "assessments": assessments}


def forecast_crew(crew_id):
    assessment = assess_crew(crew_id)
    if assessment is None:
        return None

    score = assessment["score"]
    horizons = {}

    if score is not None:
        bin_index = int(np.searchsorted(FORECAST_EDGES, score))
        horizons = {
            f"{hours}h": FORECAST_PROBABILITIES[hours][bin_index]
            for hours in ("6", "12", "24", "48")
        }

    return {
        "crew_id": crew_id,
        "as_of": assessment["timestamp"],
        "current_triage": assessment["triage"],
        "current_score": score,
        "scenario_probability": horizons,
        "new_scenario_within_48h": NEW_SCENARIO_48H_BASE_RATE if score is not None else None,
        "method": "score_bins_lookup",
        "note": "Probability that a health scenario is active at t+horizon.",
        "disclaimer": DISCLAIMER,
    }


def detect_anomalies(crew_id=None, hours=24):
    crew_ids = [crew_id] if crew_id else health_repository.get_crew_ids()
    steps = hours * 12
    episodes = []

    for cid in crew_ids:
        rows = health_repository.get_joined_history(cid, 1000)
        if not rows:
            continue

        results = ml_service.assess_rows(rows)
        window = list(zip(rows, results))[-steps:]

        current = None
        for row, result in window:
            active = result["triage"] in ("Advisory", "Critical")

            if active and current is None:
                current = {"crew_id": cid, "start": result["timestamp"],
                           "end": result["timestamp"], "peak_level": result["triage"],
                           "peak_score": result["score"],
                           "top_driver": (result["drivers"][0]["variable"]
                                          if result["drivers"] else None)}
            elif active:
                current["end"] = result["timestamp"]
                if result["triage"] == "Critical":
                    current["peak_level"] = "Critical"
                if (result["score"] or 0) > (current["peak_score"] or 0):
                    current["peak_score"] = result["score"]
            elif current is not None:
                episodes.append(current)
                current = None

        if current is not None:
            current["ongoing"] = True
            episodes.append(current)

    return {"window_hours": hours, "total_episodes": len(episodes),
            "episodes": episodes}


def cabin_status():
    latest = health_repository.get_latest_cabin()
    if latest is None:
        return None

    flags = {}
    co2 = _to_float(latest.get("co2_ppm"))
    pressure = _to_float(latest.get("cabin_pressure_kpa"))
    temp = _to_float(latest.get("cabin_temp_c"))

    flags["co2"] = "high" if co2 is not None and co2 > 2500 else "ok"
    flags["pressure"] = (
        "out_of_range" if pressure is not None and not 97 <= pressure <= 104.5
        else "ok"
    )
    flags["temperature"] = (
        "out_of_range" if temp is not None and not 18 <= temp <= 27 else "ok"
    )

    return {"latest": latest, "flags": flags,
            "note": "Flag limits are illustrative heuristics."}