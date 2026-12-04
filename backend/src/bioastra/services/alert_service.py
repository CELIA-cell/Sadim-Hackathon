import uuid

from bioastra.repositories import (
    alert_repository,
    health_repository,
    inventory_repository,
    mission_config_repository,
)
from bioastra.services import (
    health_service,
    live_dtn_service,
    simulation_service,
)


def _build_dtn_payload(alert, assessment):
    return {
        "alert_id": alert["alert_id"],
        "crew_id": alert["crew_id"],
        "level": alert["level"],
        "score": alert["score"],
        "drivers": assessment["drivers"],
        "recommended_action_id": alert["recommended_action_id"],
        "detected_at_utc": alert["detected_at_utc"],
        "disclaimer": health_service.DISCLAIMER,
    }


def _send_critical_to_earth(alert, assessment):
    message = live_dtn_service.create_message(
        sender="HABITAT",
        recipient="EARTH_MEDICAL",
        message_type="CRITICAL_HEALTH_ALERT",
        payload=_build_dtn_payload(alert, assessment),
        priority="CRITICAL",
    )
    return message["message_id"]


# ---------------------------------------------------------------------
# Scan: open / escalate alerts from the live assessment
# ---------------------------------------------------------------------

def scan_alerts():
    """Assess every astronaut and open/escalate alerts. Idempotent."""

    created, escalated, unchanged, nominal = [], [], [], []

    for crew_id in health_repository.get_crew_ids():
        assessment = health_service.assess_crew(crew_id)

        if assessment is None or assessment["triage"] not in ("Advisory", "Critical"):
            nominal.append(crew_id)
            continue

        level = assessment["triage"].upper()
        decision = assessment["decision"] or {}
        driver = (assessment["drivers"][0]["variable"]
                  if assessment["drivers"] else None)
        action_id = decision.get("action_id")
        action_ready = decision.get("status") == "available_for_review"

        existing = alert_repository.get_open_for_crew(crew_id)

        if existing is None:
            alert = alert_repository.create_alert({
                "alert_id": str(uuid.uuid4()),
                "crew_id": crew_id,
                "level": level,
                "score": assessment["score"],
                "driver": driver,
                "indication": decision.get("indication"),
                "recommended_action_id": action_id if action_ready else None,
                "action_status": "PROPOSED" if action_ready else "NONE",
                "detected_at_utc": assessment["timestamp"],
            })

            if level == "CRITICAL":
                message_id = _send_critical_to_earth(alert, assessment)
                alert = alert_repository.update_alert(
                    alert["alert_id"], dtn_message_id=message_id)

            created.append(alert)

        elif existing["level"] == "ADVISORY" and level == "CRITICAL":
            alert = alert_repository.update_alert(
                existing["alert_id"],
                level="CRITICAL",
                score=assessment["score"],
                driver=driver,
                indication=decision.get("indication"),
                recommended_action_id=action_id if action_ready else None,
                action_status="PROPOSED" if action_ready else "NONE",
                detected_at_utc=assessment["timestamp"],
            )
            message_id = _send_critical_to_earth(alert, assessment)
            alert = alert_repository.update_alert(
                alert["alert_id"], dtn_message_id=message_id)
            escalated.append(alert)

        else:
            unchanged.append(existing["alert_id"])

    return {
        "created": created,
        "escalated": escalated,
        "unchanged_open_alerts": unchanged,
        "nominal_or_insufficient_crew": nominal,
    }


# ---------------------------------------------------------------------
# Demo / integration test: alert created from a simulated scenario
# ---------------------------------------------------------------------

def create_from_simulation(crew_id, scenario, link_profile_id="MARS_22M"):
    """Create a real alert from a simulated scenario. Returns (result, error)."""

    simulation = simulation_service.run_simulation(
        crew_id, scenario, link_profile_id)

    if simulation["first_alert_minute"] is None:
        return {
            "created": False,
            "reason": "scenario raised no alert",
            "simulation": {"scenario": scenario, "engine": simulation["engine"]},
        }, None

    if alert_repository.get_open_for_crew(crew_id):
        return None, "open_alert_exists"

    critical = simulation["first_critical_minute"] is not None
    minute = (simulation["first_critical_minute"] if critical
              else simulation["first_alert_minute"])
    point = next(t for t in simulation["timeline"] if t["minute"] == minute)
    decision = simulation["decision_at_first_alert"] or {}
    action_ready = decision.get("status") == "available_for_review"

    alert = alert_repository.create_alert({
        "alert_id": str(uuid.uuid4()),
        "crew_id": crew_id,
        "level": "CRITICAL" if critical else "ADVISORY",
        "score": point["score"],
        "driver": None,
        "indication": decision.get("indication"),
        "recommended_action_id": decision.get("action_id") if action_ready else None,
        "action_status": "PROPOSED" if action_ready else "NONE",
        "detected_at_utc": point["timestamp"],
    })

    if critical:
        message_id = _send_critical_to_earth(alert, {"drivers": []})
        alert = alert_repository.update_alert(
            alert["alert_id"], dtn_message_id=message_id)

    return {"created": True, "alert": alert, "decision": decision}, None


# ---------------------------------------------------------------------
# Alert lifecycle
# ---------------------------------------------------------------------

def list_alerts(status=None, level=None, crew_id=None, limit=100):
    alerts = alert_repository.list_alerts(status, level, crew_id, limit)
    return {"total_alerts": len(alerts), "alerts": alerts}


def get_alert(alert_id):
    return alert_repository.get_alert(alert_id)


def acknowledge(alert_id):
    alert = alert_repository.get_alert(alert_id)
    if alert is None:
        return None
    if alert["status"] == "RESOLVED":
        return alert
    return alert_repository.update_alert(alert_id, status="ACKNOWLEDGED")


def resolve(alert_id):
    if alert_repository.get_alert(alert_id) is None:
        return None
    return alert_repository.update_alert(alert_id, status="RESOLVED")


def validate_countermeasure(alert_id, action_id=None, validated_by="commander"):
    """Human validation of a countermeasure; consumes stock. Returns (result, error)."""

    alert = alert_repository.get_alert(alert_id)
    if alert is None:
        return None, "alert_not_found"

    if alert["action_status"] == "VALIDATED":
        return None, "already_validated"

    action_id = action_id or alert["recommended_action_id"]
    if not action_id:
        return None, "no_action_available"

    countermeasure = mission_config_repository.get_countermeasure_by_id(action_id)
    if countermeasure is None:
        return None, "unknown_action"

    inventory_after = None
    resource = countermeasure["required_resource"]

    if resource:
        inventory_after = inventory_repository.consume_inventory(
            resource, countermeasure["units_per_use"])
        if inventory_after is None:
            return None, "insufficient_stock"

    updated = alert_repository.update_alert(
        alert_id,
        action_status="VALIDATED",
        recommended_action_id=action_id,
        status="ACKNOWLEDGED",
    )

    return {
        "alert": updated,
        "countermeasure": countermeasure,
        "validated_by": validated_by,
        "inventory_after": inventory_after,
        "disclaimer": health_service.DISCLAIMER,
    }, None


def reject_countermeasure(alert_id):
    alert = alert_repository.get_alert(alert_id)
    if alert is None:
        return None, "alert_not_found"
    if alert["action_status"] == "VALIDATED":
        return None, "already_validated"
    return alert_repository.update_alert(alert_id, action_status="REJECTED"), None