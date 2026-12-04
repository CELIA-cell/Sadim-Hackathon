
from bioastra.database.connection import get_connection
from datetime import datetime, timezone

def create_live_message(message):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO dtn_live_messages (
                message_id,
                sender,
                recipient,
                message_type,
                payload_json,
                priority,
                status,
                created_at_utc,
                max_attempts
            )
            VALUES (?, ?, ?, ?, ?, ?, 'PENDING', ?, ?)
        """, (
            message["message_id"],
            message["sender"],
            message["recipient"],
            message["message_type"],
            message["payload_json"],
            message["priority"],
            message["created_at_utc"],
            message["max_attempts"]
        ))

        row = connection.execute("""
            SELECT *
            FROM dtn_live_messages
            WHERE message_id = ?
        """, (message["message_id"],)).fetchone()

        return dict(row)


def get_live_message(message_id):
    with get_connection() as connection:
        row = connection.execute("""
            SELECT *
            FROM dtn_live_messages
            WHERE message_id = ?
        """, (message_id,)).fetchone()

        return dict(row) if row else None


def get_live_messages(limit=100, status=None):
    with get_connection() as connection:

        if status is not None:
            rows = connection.execute("""
                SELECT *
                FROM dtn_live_messages
                WHERE status = ?
                ORDER BY created_at_utc DESC
                LIMIT ?
            """, (status, limit)).fetchall()
        else:
            rows = connection.execute("""
                SELECT *
                FROM dtn_live_messages
                ORDER BY created_at_utc DESC
                LIMIT ?
            """, (limit,)).fetchall()

        return [dict(row) for row in rows]


def claim_next_pending_message(link_profile_id):
    with get_connection() as connection:

        # Select the highest-priority pending message.
        row = connection.execute("""
            SELECT message_id
            FROM dtn_live_messages
            WHERE status = 'PENDING'
            ORDER BY
                CASE priority
                    WHEN 'CRITICAL' THEN 1
                    WHEN 'HIGH' THEN 2
                    WHEN 'NORMAL' THEN 3
                    WHEN 'LOW' THEN 4
                    ELSE 5
                END,
                created_at_utc ASC
            LIMIT 1
        """).fetchone()

        if row is None:
            return None

        message_id = row["message_id"]

        # Only one worker can successfully claim this message.
        cursor = connection.execute("""
            UPDATE dtn_live_messages
            SET
                status = 'IN_TRANSIT',
                link_profile_id = ?,
                last_attempt_at_utc = strftime(
                    '%Y-%m-%dT%H:%M:%fZ', 'now'
                ),
                attempt_count = attempt_count + 1
            WHERE message_id = ?
            AND status = 'PENDING'
        """, (link_profile_id, message_id))

        if cursor.rowcount == 0:
            return None

        updated_row = connection.execute("""
            SELECT *
            FROM dtn_live_messages
            WHERE message_id = ?
        """, (message_id,)).fetchone()

        return dict(updated_row)


def update_message_status(message_id, status, error=None):
    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE dtn_live_messages
            SET
                status = ?,
                last_error = ?
            WHERE message_id = ?
        """, (status, error, message_id))

        if cursor.rowcount == 0:
            return None

        row = connection.execute("""
            SELECT *
            FROM dtn_live_messages
            WHERE message_id = ?
        """, (message_id,)).fetchone()

        return dict(row)
def _now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def mark_arrived(message_id):
    """IN_TRANSIT -> AWAITING_ACK (message received on the other side)."""

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE dtn_live_messages
            SET status = 'AWAITING_ACK', delivered_at_utc = ?
            WHERE message_id = ? AND status = 'IN_TRANSIT'
        """, (_now(), message_id))

        if cursor.rowcount == 0:
            return None

        row = connection.execute(
            "SELECT * FROM dtn_live_messages WHERE message_id = ?",
            (message_id,)
        ).fetchone()

        connection.execute("""
            INSERT OR IGNORE INTO dtn_received_messages
                (message_id, sender, recipient, received_at_utc)
            VALUES (?, ?, ?, ?)
        """, (message_id, row["sender"], row["recipient"], _now()))

        return dict(row)


def acknowledge_message(message_id, acknowledged_by):
    """AWAITING_ACK -> DELIVERED."""

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE dtn_live_messages
            SET status = 'DELIVERED', acknowledged_at_utc = ?
            WHERE message_id = ? AND status = 'AWAITING_ACK'
        """, (_now(), message_id))

        if cursor.rowcount == 0:
            return None

        connection.execute("""
            INSERT OR IGNORE INTO dtn_acknowledgements
                (message_id, acknowledged_by, acknowledged_at_utc)
            VALUES (?, ?, ?)
        """, (message_id, acknowledged_by, _now()))

        row = connection.execute(
            "SELECT * FROM dtn_live_messages WHERE message_id = ?",
            (message_id,)
        ).fetchone()

        return dict(row)


def requeue_or_fail(message_id, error):
    """Retry (PENDING) while attempts remain, otherwise FAILED."""

    with get_connection() as connection:
        row = connection.execute("""
            SELECT attempt_count, max_attempts
            FROM dtn_live_messages
            WHERE message_id = ? AND status IN ('IN_TRANSIT', 'AWAITING_ACK')
        """, (message_id,)).fetchone()

        if row is None:
            return None

        new_status = (
            "FAILED" if row["attempt_count"] >= row["max_attempts"] else "PENDING"
        )

        connection.execute("""
            UPDATE dtn_live_messages
            SET status = ?, last_error = ?
            WHERE message_id = ?
        """, (new_status, error, message_id))

        updated = connection.execute(
            "SELECT * FROM dtn_live_messages WHERE message_id = ?",
            (message_id,)
        ).fetchone()

        return dict(updated)