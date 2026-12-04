
import json
import uuid
from datetime import datetime, timezone

from bioastra.repositories import live_dtn_repository
from bioastra.repositories import mission_config_repository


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
    """Retrieve one live message by its ID."""

    return live_dtn_repository.get_live_message(message_id)


def get_messages(limit=100, status=None):
    """Retrieve live messages, optionally filtered by status."""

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
    """
    Prepare the highest-priority pending message for transmission.

    A zero-bandwidth link represents a blackout.
    In that case, the message remains PENDING.
    """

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

DTN_HEADER_BYTES = 64


def estimate_transmission(profile, payload_bytes):
    """Simulated transfer time over a DTN link profile."""

    bandwidth = profile["bandwidth_kbps"]
    light_time = profile["one_way_light_time_sec"]

    if bandwidth <= 0:
        return {
            "possible": False,
            "reason": "COMMUNICATION_BLACKOUT",
            "profile_id": profile["profile_id"],
        }

    total_bytes = payload_bytes + DTN_HEADER_BYTES
    transmission = total_bytes * 8 / (bandwidth * 1000)

    return {
        "possible": True,
        "profile_id": profile["profile_id"],
        "total_bytes": total_bytes,
        "transmission_seconds": round(transmission, 3),
        "one_way_light_time_seconds": light_time,
        "delivery_eta_seconds": round(transmission + light_time, 3),
        "ack_round_trip_seconds": round(transmission + 2 * light_time, 3),
    }


def estimate_for_message(message, profile):
    size = len(message["payload_json"].encode("utf-8"))
    return estimate_transmission(profile, size)


def mark_arrived(message_id):
    return live_dtn_repository.mark_arrived(message_id)


def acknowledge(message_id, acknowledged_by):
    return live_dtn_repository.acknowledge_message(message_id, acknowledged_by)


def report_failure(message_id, error):
    return live_dtn_repository.requeue_or_fail(message_id, error or "TRANSMISSION_FAILED")