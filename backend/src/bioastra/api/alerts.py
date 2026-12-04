from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from bioastra.services import alert_service


router = APIRouter(
    prefix="/alerts",
    tags=["Health Alerts"]
)


class ValidateCountermeasureRequest(BaseModel):
    action_id: Optional[str] = None
    validated_by: str = "commander"


ERROR_MAP = {
    "alert_not_found": (404, "Alert not found"),
    "already_validated": (409, "Countermeasure already validated"),
    "no_action_available": (400, "No countermeasure proposed; provide action_id"),
    "unknown_action": (404, "Countermeasure not found"),
    "insufficient_stock": (409, "Insufficient stock for this countermeasure"),
}


def _raise(error):
    status_code, detail = ERROR_MAP[error]
    raise HTTPException(status_code=status_code, detail=detail)


@router.get("/")
def list_alerts(
    status: Optional[str] = Query(default=None, pattern="^(OPEN|ACKNOWLEDGED|RESOLVED)$"),
    level: Optional[str] = Query(default=None, pattern="^(ADVISORY|CRITICAL)$"),
    crew_id: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=1000)
):

    return alert_service.list_alerts(status, level, crew_id, limit)


@router.post("/scan")
def scan_alerts():
    """Assess all crew, open or escalate alerts, queue CRITICAL ones on DTN."""

    return alert_service.scan_alerts()


@router.get("/{alert_id}")
def get_alert(alert_id: str):

    result = alert_service.get_alert(alert_id)

    if result is None:
        raise HTTPException(status_code=404, detail="Alert not found")

    return result


@router.post("/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: str):

    result = alert_service.acknowledge(alert_id)

    if result is None:
        raise HTTPException(status_code=404, detail="Alert not found")

    return result


@router.post("/{alert_id}/resolve")
def resolve_alert(alert_id: str):

    result = alert_service.resolve(alert_id)

    if result is None:
        raise HTTPException(status_code=404, detail="Alert not found")

    return result


@router.post("/{alert_id}/countermeasure/validate")
def validate_countermeasure(
    alert_id: str,
    body: ValidateCountermeasureRequest = ValidateCountermeasureRequest()
):

    result, error = alert_service.validate_countermeasure(
        alert_id, body.action_id, body.validated_by)

    if error:
        _raise(error)

    return result


@router.post("/{alert_id}/countermeasure/reject")
def reject_countermeasure(alert_id: str):

    result, error = alert_service.reject_countermeasure(alert_id)

    if error:
        _raise(error)

    return result