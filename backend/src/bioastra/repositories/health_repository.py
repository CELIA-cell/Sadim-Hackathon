from bioastra.database.connection import get_connection


def get_crew_ids():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT crew_id FROM crew_members ORDER BY crew_id"
        ).fetchall()
        return [row["crew_id"] for row in rows]


def get_joined_history(crew_id, limit=1000):
    """Biometrics joined with cabin context, returned oldest -> newest."""

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                b.timestamp_utc,
                b.mission_day,
                b.crew_id,
                b.heart_rate_bpm,
                b.hrv_rmssd_ms,
                b.bp_systolic_mmhg,
                b.bp_diastolic_mmhg,
                b.spo2_pct,
                b.core_temp_c,
                b.sleep_hours_last_24h,
                b.exercise_min_last_24h,
                b.cumulative_rad_msv,
                c.cabin_pressure_kpa,
                c.co2_ppm,
                c.cabin_temp_c,
                c.ambient_radiation_usv_hr,
                c.lighting_mode
            FROM biometric_measurements b
            LEFT JOIN cabin_measurements c
                ON c.timestamp_utc = b.timestamp_utc
            WHERE b.crew_id = ?
            ORDER BY b.timestamp_utc DESC
            LIMIT ?
        """, (crew_id, limit)).fetchall()

        return [dict(row) for row in reversed(rows)]


def get_latest_cabin():
    with get_connection() as connection:
        row = connection.execute("""
            SELECT *
            FROM cabin_measurements
            ORDER BY timestamp_utc DESC
            LIMIT 1
        """).fetchone()

        return dict(row) if row else None


def get_cabin_history(limit=288):
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM cabin_measurements
            ORDER BY timestamp_utc DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in reversed(rows)]