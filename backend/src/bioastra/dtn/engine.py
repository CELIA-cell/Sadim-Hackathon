
from datetime import datetime, timedelta, timezone

from bioastra.repositories import live_dtn_repository
from bioastra.repositories import mission_config_repository


# Extra time allowed for an ACK to arrive after its expected return time.
ACK_TIMEOUT_GRACE_SEC = 60


def _parse_utc(value):
    """Convert an ISO timestamp into a timezone-aware datetime."""

    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _format_utc(value):
    """Convert a datetime into a UTC ISO timestamp."""

    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _get_profile(profile_id):
    return mission_config_repository.get_dtn_link_profile_by_id(profile_id)


def _calculate_delivery_time(message, profile):
    """
    Calculate arrival time:
    one-way light time + payload transmission time.
    """

    bandwidth_kbps = profile["bandwidth_kbps"]
    light_time = profile["one_way_light_time_sec"]

    if bandwidth_kbps <= 0:
        raise ValueError("The communication link has zero bandwidth.")

    payload_size_bytes = len(message["payload_json"].encode("utf-8"))

    transmission_seconds = (
        payload_size_bytes * 8
    ) / (bandwidth_kbps * 1000)

    started_at = _parse_utc(message["last_attempt_at_utc"])

    return started_at + timedelta(
        seconds=light_time + transmission_seconds
    )


def _calculate_acknowledgement_time(message, profile):
    """Calculate when the ACK should arrive at the original sender."""

    delivered_at = _parse_utc(message["delivered_at_utc"])

    return delivered_at + timedelta(
        seconds=profile["one_way_light_time_sec"]
    )


def process_due_messages(now=None):
    """
    Process transmissions, acknowledgements, and expired ACK timeouts.

    Pass 'now' explicitly when testing. Otherwise, UTC current time is used.
    """

    current_time = now or datetime.now(timezone.utc)

    if current_time.tzinfo is None:
        raise ValueError("now must be timezone-aware.")

    current_time = current_time.astimezone(timezone.utc)

    delivered_count = 0
    acknowledged_count = 0
    ack_timeout_count = 0
    errors = []

    # Stage 1: Process messages that have completed their outbound journey.
    in_transit = live_dtn_repository.get_live_messages(
        limit=1000,
        status="IN_TRANSIT"
    )

    for message in in_transit:
        try:
            profile = _get_profile(message["link_profile_id"])

            if profile is None:
                raise ValueError("Communication profile no longer exists.")

            delivery_time = _calculate_delivery_time(message, profile)

            if current_time >= delivery_time:
                message["delivered_at_utc"] = _format_utc(delivery_time)

                is_new = live_dtn_repository.record_message_receipt(message)

                if is_new:
                    delivered_count += 1

        except Exception as error:
            errors.append({
                "message_id": message["message_id"],
                "error": str(error)
            })

            live_dtn_repository.retry_or_fail_message(
                message["message_id"],
                str(error)
            )

    # Stage 2: Process ACK arrivals and ACK timeouts.
    awaiting_ack = live_dtn_repository.get_live_messages(
        limit=1000,
        status="AWAITING_ACK"
    )

    for message in awaiting_ack:
        try:
            profile = _get_profile(message["link_profile_id"])

            if profile is None:
                raise ValueError("Communication profile no longer exists.")

            acknowledgement_time = _calculate_acknowledgement_time(
                message,
                profile
            )

            ack_status = message["ack_status"]

            # Case 1: ACK was lost. Wait until its timeout expires.
            if ack_status == "LOST":

                timeout_time = acknowledgement_time + timedelta(
                    seconds=ACK_TIMEOUT_GRACE_SEC
                )

                if current_time >= timeout_time:
                    updated_message = live_dtn_repository.retry_or_fail_message(
                        message["message_id"],
                        "Acknowledgement timeout: ACK was not received."
                    )

                    if updated_message:
                        ack_timeout_count += 1

            # Case 2: ACK is still expected and its return journey is complete.
            elif (
                ack_status == "PENDING"
                and current_time >= acknowledgement_time
            ):

                is_new = live_dtn_repository.record_acknowledgement(
    message["message_id"],
    message["recipient"],
    _format_utc(acknowledgement_time),
    message["attempt_count"]
)

                if is_new:
                    acknowledged_count += 1

        except Exception as error:
            errors.append({
                "message_id": message["message_id"],
                "error": str(error)
            })

    return {
        "processed_at_utc": _format_utc(current_time),
        "messages_delivered": delivered_count,
        "acknowledgements_received": acknowledged_count,
        "acknowledgement_timeouts": ack_timeout_count,
        "errors": errors
    }


def report_transmission_failure(message_id, reason):
    """Report a transmission failure and schedule a retry if possible."""

    message = live_dtn_repository.get_live_message(message_id)

    if message is None:
        raise ValueError("Message not found.")

    if message["status"] != "IN_TRANSIT":
        raise ValueError(
            "Only messages currently IN_TRANSIT can be failed this way."
        )

    return live_dtn_repository.retry_or_fail_message(
        message_id,
        reason
    )
