from bioastra.database.connection import get_connection


def get_all_crew():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                c.crew_id,
                c.crew_name,

                b.timestamp_utc,
                b.heart_rate_bpm,
                b.hrv_rmssd_ms,
                b.bp_systolic_mmhg,
                b.bp_diastolic_mmhg,
                b.spo2_pct,
                b.core_temp_c,
                b.sleep_hours_last_24h,
                b.exercise_min_last_24h

            FROM crew_members c

            LEFT JOIN biometric_measurements b
                ON b.measurement_id = (
                    SELECT b2.measurement_id
                    FROM biometric_measurements b2
                    WHERE b2.crew_id = c.crew_id
                    ORDER BY b2.timestamp_utc DESC
                    LIMIT 1
                )

            ORDER BY c.crew_name
        """).fetchall()

        return [dict(row) for row in rows]


def get_crew_by_id(crew_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                crew_id,
                crew_name
            FROM crew_members
            WHERE crew_id = ?
        """, (crew_id,)).fetchone()

        return dict(row) if row else None


def get_latest_biometrics(crew_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT *
            FROM biometric_measurements
            WHERE crew_id = ?
            ORDER BY timestamp_utc DESC
            LIMIT 1
        """, (crew_id,)).fetchone()

        return dict(row) if row else None


def get_biometrics_history(crew_id, limit=100):

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM biometric_measurements
            WHERE crew_id = ?
            ORDER BY timestamp_utc DESC
            LIMIT ?
        """, (crew_id, limit)).fetchall()

        return [dict(row) for row in rows]