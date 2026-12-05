
import json
import uuid
from datetime import datetime, timezone

from bioastra.repositories import live_dtn_repository
from bioastra.repositories import mission_config_repository
from bioastra.dtn import engine


VALID_PRIORITIES = {"CRITICAL", "HIGH", "NORMAL", "LOW"}


def create_message(
    sender,
    recipient,
    message_type,
    payload,
    priority="NORMAL",
    max_attempts=5
):
    """Validate and store a new outgoing DTN message."""

    if not sender or not recipient:
        raise ValueError("Sender and recipient are required.")

    if not message_type:
        raise ValueError("Message type is required.")

    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary.")

    priority = priority.upper()

    if priority not in VALID_PRIORITIES:
        raise ValueError(
            f"Invalid priority. Choose one of: {', '.join(sorted(VALID_PRIORITIES))}"
        )

    if not isinstance(max_attempts, int) or max_attempts <= 0:
        raise ValueError("max_attempts must be a positive integer.")

    message = {
        "message_id": str(uuid.uuid4()),
        "sender": sender,
        "recipient": recipient,
        "message_type": message_type,
        "payload_json": json.dumps(payload),
        "priority": priority,
        "created_at_utc": datetime.now(timezone.utc).isoformat().replace(
            "+00:00", "Z"
        ),
        "max_attempts": max_attempts
    }

    return live_dtn_repository.create_live_message(message)


def get_message(message_id):
    return live_dtn_repository.get_live_message(message_id)


def get_messages(limit=100, status=None):
    if not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise ValueError("limit must be between 1 and 1000.")

    allowed_statuses = {
        "PENDING",
        "IN_TRANSIT",
        "AWAITING_ACK",
        "DELIVERED",
        "FAILED"
    }

    if status is not None:
        status = status.upper()

        if status not in allowed_statuses:
            raise ValueError("Invalid message status.")

    return live_dtn_repository.get_live_messages(limit, status)


def prepare_next_transmission(link_profile_id):
    """Claim the next message if the communication link is available."""

    profile = mission_config_repository.get_dtn_link_profile_by_id(
        link_profile_id
    )

    if profile is None:
        raise ValueError("Unknown DTN link profile.")

    bandwidth = profile["bandwidth_kbps"]

    if bandwidth <= 0:
        return {
            "transmission_started": False,
            "reason": "COMMUNICATION_BLACKOUT",
            "message": None
        }

    message = live_dtn_repository.claim_next_pending_message(
        link_profile_id
    )

    if message is None:
        return {
            "transmission_started": False,
            "reason": "NO_PENDING_MESSAGES",
            "message": None
        }

    return {
        "transmission_started": True,
        "reason": "MESSAGE_CLAIMED",
        "link_profile": profile,
        "message": message
    }


def process_due_messages(now=None):
    """Process deliveries and ACKs whose simulated time has arrived."""

    return engine.process_due_messages(now)


def report_transmission_failure(message_id, reason):
    """Report a failed transmission and apply the retry policy."""

    return engine.report_transmission_failure(message_id, reason)


def simulate_ack_loss(message_id):
    """Simulate losing an ACK for a message awaiting acknowledgement."""

    message = live_dtn_repository.get_live_message(message_id)

    if message is None:
        raise ValueError("Message not found.")

    if message["status"] != "AWAITING_ACK":
        raise ValueError(
            "ACK loss can only be simulated for messages AWAITING_ACK."
        )

    if message["ack_status"] != "PENDING":
        raise ValueError(
            "Only messages with a PENDING ACK can experience ACK loss."
        )

    updated_message = live_dtn_repository.mark_ack_lost(message_id)

    if updated_message is None:
        raise ValueError("Could not mark acknowledgement as lost.")

    return updated_message
