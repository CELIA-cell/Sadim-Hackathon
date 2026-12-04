from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from bioastra.repositories import mission_config_repository
from bioastra.services import dtn_service, earth_service, live_dtn_service


router = APIRouter(
    prefix="/earth",
    tags=["Earth Medical Control"]
)


class DtnMessageRequest(BaseModel):
    direction: Literal["habitat_to_earth", "earth_to_habitat"] = "earth_to_habitat"
    message_type: str
    payload: dict
    priority: Literal["CRITICAL", "HIGH", "NORMAL", "LOW"] = "NORMAL"


class TransmitRequest(BaseModel):
    link_profile_id: str = "MARS_22M"


class AckRequest(BaseModel):
    acknowledged_by: str = "EARTH_MEDICAL"


class FailureRequest(BaseModel):
    error: Optional[str] = None


def _message_or_404(message_id):
    message = live_dtn_service.get_message(message_id)
    if message is None:
        raise HTTPException(status_code=404, detail="DTN message not found")
    return message


# ---------------- Daily info and emergencies ----------------

@router.get("/daily-report")
def get_daily_report(crew_id: Optional[str] = None):

    return earth_service.daily_report(crew_id)


@router.get("/emergencies")
def get_emergencies():

    return earth_service.emergencies()


# ---------------- DTN queue simulation ----------------

@router.post("/dtn/messages")
def send_dtn_message(body: DtnMessageRequest):

    sender, recipient = (
        ("HABITAT", "EARTH_MEDICAL")
        if body.direction == "habitat_to_earth"
        else ("EARTH_MEDICAL", "HABITAT")
    )

    try:
        return live_dtn_service.create_message(
            sender, recipient, body.message_type, body.payload, body.priority)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/dtn/queue")
def get_dtn_queue(
    status: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=1000)
):

    try:
        messages = live_dtn_service.get_messages(limit, status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {"total_messages": len(messages), "messages": messages}


@router.post("/dtn/transmit-next")
def transmit_next(body: TransmitRequest = TransmitRequest()):
    """Claim the highest-priority PENDING message and simulate the link."""

    try:
        result = live_dtn_service.prepare_next_transmission(body.link_profile_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    if result["transmission_started"]:
        result["estimate"] = live_dtn_service.estimate_for_message(
            result["message"], result["link_profile"])

    return result


@router.post("/dtn/messages/{message_id}/arrived")
def mark_arrived(message_id: str):

    _message_or_404(message_id)
    result = live_dtn_service.mark_arrived(message_id)

    if result is None:
        raise HTTPException(status_code=409, detail="Message is not IN_TRANSIT")

    return result


@router.post("/dtn/messages/{message_id}/ack")
def acknowledge_message(message_id: str, body: AckRequest = AckRequest()):

    _message_or_404(message_id)
    result = live_dtn_service.acknowledge(message_id, body.acknowledged_by)

    if result is None:
        raise HTTPException(status_code=409, detail="Message is not AWAITING_ACK")

    return result


@router.post("/dtn/messages/{message_id}/fail")
def fail_message(message_id: str, body: FailureRequest = FailureRequest()):
    """Retry (back to PENDING) until max_attempts, then FAILED."""

    _message_or_404(message_id)
    result = live_dtn_service.report_failure(message_id, body.error)

    if result is None:
        raise HTTPException(status_code=409, detail="Message is not in transit")

    return result


@router.get("/dtn/history-stats")
def get_dtn_history_stats():

    return dtn_service.get_history_stats()


@router.get("/dtn/link-status/{profile_id}")
def get_link_status(profile_id: str):

    profile = mission_config_repository.get_dtn_link_profile_by_id(profile_id)

    if profile is None:
        raise HTTPException(status_code=404, detail="DTN link profile not found")

    return {
        "profile": profile,
        "state": "BLACKOUT" if profile["bandwidth_kbps"] <= 0 else "AVAILABLE",
    }