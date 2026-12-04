import json
import hashlib
from pathlib import Path

import pandas as pd

from bioastra.database.connection import (
    PROJECT_ROOT,
    get_connection,
)


DATA_DIR = PROJECT_ROOT / "data" / "raw" / "track3_bioastra"


def calculate_file_hash(file_path):
    """Calculate SHA-256 to identify an exact source file."""
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def normalize_timestamps(series):
    """Convert mixed timestamp formats into UTC strings."""

    raw = series.astype("string")
    numeric = pd.to_numeric(raw, errors="coerce")

    parsed = pd.Series(
        pd.NaT,
        index=series.index,
        dtype="datetime64[ns, UTC]",
    )

    numeric_mask = numeric.notna()
    text_mask = ~numeric_mask

    parsed.loc[numeric_mask] = pd.to_datetime(
        numeric.loc[numeric_mask],
        unit="s",
        utc=True,
        errors="coerce",
    )

    parsed.loc[text_mask] = pd.to_datetime(
        raw.loc[text_mask],
        format="mixed",
        utc=True,
        errors="coerce",
    )

    if parsed.isna().any():
        bad_rows = parsed[parsed.isna()].index.tolist()
        raise ValueError(
            f"Invalid timestamps at CSV rows: "
            f"{[i + 2 for i in bad_rows[:10]]}"
        )

    return parsed.dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def create_import_batch(connection, file_path, file_hash, row_count):
    """Register a file before importing its records."""

    source_file = str(file_path.relative_to(PROJECT_ROOT))

    existing = connection.execute(
        """
        SELECT batch_id
        FROM import_batches
        WHERE source_file = ? AND file_hash = ?
        """,
        (source_file, file_hash),
    ).fetchone()

    if existing:
        return None

    cursor = connection.execute(
        """
        INSERT INTO import_batches
        (source_file, file_hash, row_count, status)
        VALUES (?, ?, ?, 'IMPORTING')
        """,
        (source_file, file_hash, row_count),
    )

    return cursor.lastrowid


def import_biometrics():
    file_path = DATA_DIR / "crew_biometrics_30240.csv"

    df = pd.read_csv(file_path)

    file_hash = calculate_file_hash(file_path)

    df["timestamp_utc"] = normalize_timestamps(df["timestamp"])

    numeric_columns = [
        "mission_day",
        "heart_rate_bpm",
        "hrv_rmssd_ms",
        "bp_systolic_mmhg",
        "bp_diastolic_mmhg",
        "spo2_pct",
        "core_temp_c",
        "sleep_hours_last_24h",
        "exercise_min_last_24h",
        "cumulative_rad_msv",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    with get_connection() as connection:

        batch_id = create_import_batch(
            connection, file_path, file_hash, len(df)
        )

        if batch_id is None:
            print("Biometrics already imported. Skipping.")
            return

        # Register crew members.
        crew_records = df[
            ["crew_id", "crew_name"]
        ].drop_duplicates()

        for crew_id, group in crew_records.groupby("crew_id"):
            names = group["crew_name"].dropna().unique()

            if len(names) != 1:
                raise ValueError(
                    f"Inconsistent crew names for {crew_id}: {names}"
                )

            connection.execute(
                """
                INSERT INTO crew_members (crew_id, crew_name)
                VALUES (?, ?)
                ON CONFLICT(crew_id) DO NOTHING
                """,
                (crew_id, names[0]),
            )

        columns = [
            "crew_id",
            "timestamp_utc",
            "mission_day",
            *numeric_columns[1:],
        ]

        records = []

        for index, row in df.iterrows():
            values = []

            for column in columns:
                value = row[column]

                if pd.isna(value):
                    value = None

                values.append(value)

            records.append((
                *values[:1],
                batch_id,
                index + 2,
                *values[1:],
            ))

        connection.executemany(
            """
            INSERT INTO biometric_measurements (
                crew_id,
                import_batch_id,
                source_row_number,
                timestamp_utc,
                mission_day,
                heart_rate_bpm,
                hrv_rmssd_ms,
                bp_systolic_mmhg,
                bp_diastolic_mmhg,
                spo2_pct,
                core_temp_c,
                sleep_hours_last_24h,
                exercise_min_last_24h,
                cumulative_rad_msv
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            records,
        )

        connection.execute(
            """
            UPDATE import_batches
            SET status = 'COMPLETED'
            WHERE batch_id = ?
            """,
            (batch_id,),
        )

    print(f"Imported {len(df)} biometric records.")


def import_cabin_environment():
    file_path = DATA_DIR / "cabin_environment_6048.csv"

    df = pd.read_csv(file_path)

    file_hash = calculate_file_hash(file_path)

    df["timestamp_utc"] = normalize_timestamps(df["timestamp"])

    numeric_columns = [
        "mission_day",
        "cabin_pressure_kpa",
        "co2_ppm",
        "cabin_temp_c",
        "ambient_radiation_usv_hr",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    with get_connection() as connection:

        batch_id = create_import_batch(
            connection, file_path, file_hash, len(df)
        )

        if batch_id is None:
            print("Cabin data already imported. Skipping.")
            return

        records = []

        for index, row in df.iterrows():
            values = []

            for column in numeric_columns:
                value = row[column]
                values.append(None if pd.isna(value) else value)

            records.append((
                batch_id,
                index + 2,
                row["timestamp_utc"],
                *values,
                None if pd.isna(row["lighting_mode"])
                else row["lighting_mode"],
            ))

        connection.executemany(
            """
            INSERT INTO cabin_measurements (
                import_batch_id,
                source_row_number,
                timestamp_utc,
                mission_day,
                cabin_pressure_kpa,
                co2_ppm,
                cabin_temp_c,
                ambient_radiation_usv_hr,
                lighting_mode
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            records,
        )

        connection.execute(
            """
            UPDATE import_batches
            SET status = 'COMPLETED'
            WHERE batch_id = ?
            """,
            (batch_id,),
        )

    print(f"Imported {len(df)} cabin records.")

def import_dtn_historical_packets():
    file_path = DATA_DIR / "dtn_historical_packet_log_5500.csv"

    df = pd.read_csv(file_path)

    required_columns = [
        "packet_id",
        "created_utc",
        "crew_id",
        "priority",
        "payload_bytes",
        "status",
        "retransmit_count",
    ]

    if list(df.columns) != required_columns:
        raise ValueError(
            f"Unexpected DTN CSV columns: {list(df.columns)}"
        )

    if df.isna().any().any():
        raise ValueError("DTN historical CSV contains missing values.")

    if df["packet_id"].duplicated().any():
        raise ValueError("Duplicate packet IDs found in DTN history.")

    df["created_utc"] = pd.to_datetime(
        df["created_utc"],
        utc=True,
        errors="raise",
    ).dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    file_hash = calculate_file_hash(file_path)

    with get_connection() as connection:
        batch_id = create_import_batch(
            connection, file_path, file_hash, len(df)
        )

        if batch_id is None:
            print("Historical DTN packets already imported. Skipping.")
            return

        records = [
            (
                row.packet_id,
                batch_id,
                index + 2,
                row.created_utc,
                row.crew_id,
                row.priority,
                int(row.payload_bytes),
                row.status,
                int(row.retransmit_count),
            )
            for index, row in enumerate(df.itertuples(index=False))
        ]

        connection.executemany(
            """
            INSERT INTO dtn_historical_packets (
                packet_id,
                import_batch_id,
                source_row_number,
                created_utc,
                crew_id,
                priority,
                payload_bytes,
                status,
                retransmit_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            records,
        )

        connection.execute(
            """
            UPDATE import_batches
            SET status = 'COMPLETED'
            WHERE batch_id = ?
            """,
            (batch_id,),
        )

    print(f"Imported {len(df)} historical DTN packets.")


def import_mission_configuration():
    file_path = DATA_DIR / "countermeasures_inventory_and_links.json"

    with open(file_path, "r", encoding="utf-8") as file:
        config = json.load(file)

    with get_connection() as connection:

        # 1. Countermeasure definitions
        for item in config["permitted_countermeasures"]:
            connection.execute(
                """
                INSERT OR IGNORE INTO countermeasures (
                    action_id,
                    name,
                    indication,
                    required_resource,
                    units_per_use
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    item["action_id"],
                    item["name"],
                    item["indication"],
                    item["required_resource"],
                    item["units_per_use"],
                ),
            )

        # 2. Available inventory
        for resource_id, quantity in config["shipboard_inventory"].items():
            connection.execute(
                """
                INSERT OR IGNORE INTO inventory (
                    resource_id,
                    available_quantity
                )
                VALUES (?, ?)
                """,
                (resource_id, quantity),
            )

        # 3. DTN communication profiles
        for profile in config["dtn_mission_profiles"]:
            connection.execute(
                """
                INSERT OR IGNORE INTO dtn_link_profiles (
                    profile_id,
                    label,
                    one_way_light_time_sec,
                    bandwidth_kbps
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    profile["profile_id"],
                    profile["label"],
                    profile["one_way_light_time_sec"],
                    profile["bandwidth_kbps"],
                ),
            )

    print("Mission configuration imported successfully.")

if __name__ == "__main__":
    import_biometrics()
    import_cabin_environment()
    import_dtn_historical_packets()
    import_mission_configuration()
