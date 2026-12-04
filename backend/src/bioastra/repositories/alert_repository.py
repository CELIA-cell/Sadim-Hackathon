from datetime import datetime, timezone

from bioastra.database.connection import get_connection


UPDATABLE_FIELDS = {
    "level",
    "score",
    "driver",
    "indication",
    "recommended_action_id",
    "status",
    "action_status",
    "dtn_message_id",
    "detected_at_utc",
}


def _now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def create_alert(alert):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO alerts (
                alert_id, crew_id, level, score, driver, indication,
                recommended_action_id, status, action_status,
                detected_at_utc, created_at_utc, dtn_message_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN', ?, ?, ?, ?)
        """, (
            alert["alert_id"],
            alert["crew_id"],
            alert["level"],
            alert.get("score"),
            alert.get("driver"),
            alert.get("indication"),
            alert.get("recommended_action_id"),
            alert.get("action_status", "NONE"),
            alert["detected_at_utc"],
            _now(),
            alert.get("dtn_message_id"),
        ))

        row = connection.execute(
            "SELECT * FROM alerts WHERE alert_id = ?",
            (alert["alert_id"],)
        ).fetchone()

        return dict(row)


def get_alert(alert_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM alerts WHERE alert_id = ?", (alert_id,)
        ).fetchone()

        return dict(row) if row else None


def list_alerts(status=None, level=None, crew_id=None, limit=100):
    query = "SELECT * FROM alerts WHERE 1 = 1"
    params = []

    if status:
        query += " AND status = ?"
        params.append(status)

    if level:
        query += " AND level = ?"
        params.append(level)

    if crew_id:
        query += " AND crew_id = ?"
        params.append(crew_id)

    query += " ORDER BY created_at_utc DESC LIMIT ?"
    params.append(limit)

    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def get_open_for_crew(crew_id):
    with get_connection() as connection:
        row = connection.execute("""
            SELECT *
            FROM alerts
            WHERE crew_id = ? AND status IN ('OPEN', 'ACKNOWLEDGED')
            ORDER BY created_at_utc DESC
            LIMIT 1
        """, (crew_id,)).fetchone()

        return dict(row) if row else None


def update_alert(alert_id, **fields):
    fields = {k: v for k, v in fields.items() if k in UPDATABLE_FIELDS}

    if not fields:
        return get_alert(alert_id)

    assignments = ", ".join(f"{name} = ?" for name in fields)
    values = list(fields.values()) + [_now(), alert_id]

    with get_connection() as connection:
        cursor = connection.execute(
            f"UPDATE alerts SET {assignments}, updated_at_utc = ? "
            f"WHERE alert_id = ?",
            values,
        )

        if cursor.rowcount == 0:
            return None

        row = connection.execute(
            "SELECT * FROM alerts WHERE alert_id = ?", (alert_id,)
        ).fetchone()

        return dict(row)