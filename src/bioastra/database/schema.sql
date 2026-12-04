
CREATE TABLE IF NOT EXISTS crew_members (
    crew_id TEXT PRIMARY KEY,
    crew_name TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS import_batches (
    batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file TEXT NOT NULL,
    file_hash TEXT NOT NULL,
    imported_at_utc TEXT NOT NULL DEFAULT
        (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    row_count INTEGER DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'COMPLETED',

    UNIQUE (source_file, file_hash)
);


CREATE TABLE IF NOT EXISTS biometric_measurements (
    measurement_id INTEGER PRIMARY KEY AUTOINCREMENT,

    crew_id TEXT NOT NULL,
    import_batch_id INTEGER NOT NULL,
    source_row_number INTEGER NOT NULL,

    timestamp_utc TEXT NOT NULL,
    mission_day REAL,

    heart_rate_bpm REAL,
    hrv_rmssd_ms REAL,
    bp_systolic_mmhg REAL,
    bp_diastolic_mmhg REAL,
    spo2_pct REAL,
    core_temp_c REAL,
    sleep_hours_last_24h REAL,
    exercise_min_last_24h REAL,
    cumulative_rad_msv REAL,

    FOREIGN KEY (crew_id)
        REFERENCES crew_members(crew_id),

    FOREIGN KEY (import_batch_id)
        REFERENCES import_batches(batch_id),

    UNIQUE (import_batch_id, source_row_number)
);


CREATE TABLE IF NOT EXISTS cabin_measurements (
    measurement_id INTEGER PRIMARY KEY AUTOINCREMENT,

    import_batch_id INTEGER NOT NULL,
    source_row_number INTEGER NOT NULL,

    timestamp_utc TEXT NOT NULL,
    mission_day REAL,

    cabin_pressure_kpa REAL,
    co2_ppm REAL,
    cabin_temp_c REAL,
    ambient_radiation_usv_hr REAL,
    lighting_mode TEXT,

    FOREIGN KEY (import_batch_id)
        REFERENCES import_batches(batch_id),

    UNIQUE (import_batch_id, source_row_number)
);


-- Indexes for faster time-series retrieval
CREATE INDEX IF NOT EXISTS idx_biometrics_crew_time
ON biometric_measurements(crew_id, timestamp_utc);

CREATE INDEX IF NOT EXISTS idx_cabin_time
ON cabin_measurements(timestamp_utc);
