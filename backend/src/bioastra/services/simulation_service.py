"""Stateless mission simulation: nothing here is written to the database."""
import copy

from bioastra.repositories import (
    health_repository,
    inventory_repository,
    mission_config_repository,
)
from bioastra.services import health_service, live_dtn_service, ml_service

BASELINE_ROWS = 576   # 48 h of clean history before the injection
TOTAL_ROWS = 864      # 72 h window pulled from the database
STEP_MINUTES = 5

SCENARIOS = {
    "acute": {
        "label": "Acute coherent change",
        "effect": [26, -18, 9, 4, -1.0, 0.55], "ramp": False, "context": {},
    },
    "ramp": {
        "label": "Slow ramp over 6 h",
        "effect": [26, -18, 9, 4, -1.0, 0.55], "ramp": True, "context": {},
    },
    "moderate_pair": {
        "label": "Moderate HR / HRV / temperature drift",
        "effect": [10, -8, 0, 0, 0, 0.12], "ramp": False, "context": {},
    },
    "sleep_debt": {
        "label": "Sleep debt",
        "effect": [8, -7, 3, 1.5, -0.3, 0.15], "ramp": False,
        "context": {"sleep_hours_last_24h": ("add", -2.5)},
    },
    "radiation_event": {
        "label": "Radiation event",
        "effect": [6, -4, 2, 1, -0.2, 0.1], "ramp": False,
        "context": {"ambient_radiation_usv_hr": ("mul", 4.0)},
    },
    "sensor_fault": {
        "label": "Heart-rate sensor bias (artifact)",
        "effect": [35, 0, 0, 0, 0, 0], "ramp": False, "context": {},
    },
}


def list_scenarios():
    return [{"scenario": key, "label": value["label"]}
            for key, value in SCENARIOS.items()]


def _inject(rows, scenario, start, steps):
    spec = SCENARIOS[scenario]
    end = min(start + steps, len(rows))

    for k, idx in enumerate(range(start, end)):
        factor = min(1.0, k / 72) if spec["ramp"] else 1.0

        for column, delta in zip(ml_service.TARGETS, spec["effect"]):
            if rows[idx][column] is not None:
                rows[idx][column] += factor * delta

        for column, (operation, amount) in spec["context"].items():
            if rows[idx][column] is None:
                continue
            if operation == "add":
                rows[idx][column] += amount
            else:
                rows[idx][column] *= amount


def run_simulation(crew_id, scenario, link_profile_id="MARS_22M",
                   duration_steps=120, inventory=None):
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown scenario. Choose one of: {', '.join(SCENARIOS)}")

    if not 12 <= duration_steps <= TOTAL_ROWS - BASELINE_ROWS:
        raise ValueError("duration_steps must be between 12 and 288")

    profile = mission_config_repository.get_dtn_link_profile_by_id(link_profile_id)
    if profile is None:
        raise ValueError("Unknown DTN link profile")

    rows = health_repository.get_joined_history(crew_id, TOTAL_ROWS)
    if len(rows) < TOTAL_ROWS:
        raise ValueError(f"Not enough history for {crew_id}: need {TOTAL_ROWS} rows")

    rows = copy.deepcopy(rows)
    _inject(rows, scenario, BASELINE_ROWS, duration_steps)

    # Inventaire effectif : override de test, sinon le stock réel en base.
    if inventory is None:
        effective_inventory = {
            item["resource_id"]: item["available_quantity"]
            for item in inventory_repository.get_all_inventory()
        }
    else:
        effective_inventory = inventory

    results = ml_service.assess_rows(
        rows, n_baseline=BASELINE_ROWS, inventory=effective_inventory)

    timeline = []
    first_advisory = first_critical = None

    for k in range(duration_steps + 24):  # injection window + a short recovery tail
        idx = BASELINE_ROWS + k
        if idx >= len(results):
            break

        result = results[idx]
        minute = k * STEP_MINUTES
        timeline.append({"minute": minute, "timestamp": result["timestamp"],
                         "triage": result["triage"], "score": result["score"]})

        if result["triage"] in ("Advisory", "Critical") and first_advisory is None:
            first_advisory = idx
        if result["triage"] == "Critical" and first_critical is None:
            first_critical = idx

    decision_idx = first_critical if first_critical is not None else first_advisory
    decision = None
    dtn = None

    if decision_idx is not None:
        result = results[decision_idx]
        decision = health_service.build_decision(
            result["triage"], result["drivers"], rows[decision_idx],
            rows[:decision_idx + 1], effective_inventory,
            engine_option=result.get("protocol_option"))

        payload = {"crew_id": crew_id, "level": result["triage"],
                   "score": result["score"], "drivers": result["drivers"],
                   "recommended_action_id": (decision or {}).get("action_id")}
        size = len(str(payload).encode("utf-8"))
        dtn = live_dtn_service.estimate_transmission(profile, size)

        if first_critical is not None and dtn["possible"]:
            critical_minute = (first_critical - BASELINE_ROWS) * STEP_MINUTES
            dtn["earth_receives_at_minute"] = round(
                critical_minute + dtn["delivery_eta_seconds"] / 60, 2)

    return {
        "crew_id": crew_id,
        "scenario": scenario,
        "label": SCENARIOS[scenario]["label"],
        "engine": results[-1]["engine"],
        "link_profile": profile,
        "first_alert_minute": (None if first_advisory is None
                               else (first_advisory - BASELINE_ROWS) * STEP_MINUTES),
        "first_critical_minute": (None if first_critical is None
                                  else (first_critical - BASELINE_ROWS) * STEP_MINUTES),
        "priority_packet_requested": first_critical is not None,
        "decision_at_first_alert": decision,
        "dtn_estimate": dtn,
        "timeline": timeline,
        "persisted": False,
        "disclaimer": health_service.DISCLAIMER,
    }


def estimate_dtn(payload_bytes, link_profile_id=None):
    if link_profile_id:
        profiles = [mission_config_repository.get_dtn_link_profile_by_id(link_profile_id)]
        if profiles[0] is None:
            raise ValueError("Unknown DTN link profile")
    else:
        profiles = mission_config_repository.get_all_dtn_link_profiles()

    return [live_dtn_service.estimate_transmission(p, payload_bytes) for p in profiles]