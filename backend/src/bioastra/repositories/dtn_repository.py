
from bioastra.database.connection import get_connection


def get_all_historical_packets(limit=100):

    if limit <= 0:
        raise ValueError("Limit must be greater than zero.")

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                packet_id,
                created_utc,
                crew_id,
                priority,
                payload_bytes,
                status,
                retransmit_count
            FROM dtn_historical_packets
            ORDER BY created_utc DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]


def get_historical_packet_by_id(packet_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                packet_id,
                created_utc,
                crew_id,
                priority,
                payload_bytes,
                status,
                retransmit_count
            FROM dtn_historical_packets
            WHERE packet_id = ?
        """, (packet_id,)).fetchone()

        return dict(row) if row else None


def get_historical_packet_count():

    with get_connection() as connection:

        row = connection.execute("""
            SELECT COUNT(*) AS total
            FROM dtn_historical_packets
        """).fetchone()

        return row["total"]
