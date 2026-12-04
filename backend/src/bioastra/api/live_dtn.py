
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from bioastra.services import live_dtn_service


router = APIRouter(
    prefix="/api/dtn/live",
    tags=["Live DTN Communication"]
)


# --------------------------------------------------
# Request schemas
# --------------------------------------------------

class CreateMessageRequest(BaseModel):
    sender: str = Field(min_length=1)
    recipient: str = Field(min_length=1)
    message_type: str = Field(min_length=1)
    payload: dict[str, Any]
    priority: Literal["CRITICAL", "HIGH", "NORMAL", "LOW"] = "NORMAL"
    max_attempts: int = Field(default=5, ge=1)


class ProcessMessagesRequest(BaseModel):
    # Optional simulated UTC time.
    # If omitted, the engine uses the actual current UTC time.
    now: datetime | None = None


class TransmissionFailureRequest(BaseModel):
    reason: str = Field(min_length=1)


# --------------------------------------------------
# Create and inspect messages
# --------------------------------------------------

@router.post("/messages", status_code=201)
def create_message(request: CreateMessageRequest):
    try:
        return live_dtn_service.create_message(
            sender=request.sender,
            recipient=request.recipient,
            message_type=request.message_type,
            payload=request.payload,
            priority=request.priority,
            max_attempts=request.max_attempts
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/messages")
def get_messages(
    limit: int = Query(default=100, ge=1, le=1000),
    status: str | None = None
):
    try:
        messages = live_dtn_service.get_messages(limit, status)

        return {
            "total_returned": len(messages),
            "messages": messages
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/messages/{message_id}")
def get_message(message_id: str):
    message = live_dtn_service.get_message(message_id)

    if message is None:
        raise HTTPException(
            status_code=404,
            detail="Live message not found."
        )

    return message


# --------------------------------------------------
# Transmission operations
# --------------------------------------------------

@router.post("/transmit/{link_profile_id}")
def transmit_next_message(link_profile_id: str):
    try:
        return live_dtn_service.prepare_next_transmission(
            link_profile_id
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/process")
def process_messages(request: ProcessMessagesRequest):
    if request.now is not None and request.now.tzinfo is None:
        raise HTTPException(
            status_code=400,
            detail="The simulated time must include a timezone."
        )

    return live_dtn_service.process_due_messages(request.now)


@router.post("/messages/{message_id}/fail")
def report_transmission_failure(
    message_id: str,
    request: TransmissionFailureRequest
):
    try:
        return live_dtn_service.report_transmission_failure(
            message_id,
            request.reason
        )
    except ValueError as error:
        status_code = 404 if str(error) == "Message not found." else 400
        raise HTTPException(status_code=status_code, detail=str(error))   
@router.post("/messages/{message_id}/lose-ack")
def simulate_ack_loss(message_id: str):
    try:
        return live_dtn_service.simulate_ack_loss(message_id)

    except ValueError as error:
        status_code = 404 if str(error) == "Message not found." else 400
        raise HTTPException(
            status_code=status_code,
            detail=str(error)
        )