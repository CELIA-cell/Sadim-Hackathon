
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


-- =====================================================
-- Historical DTN packet records
-- =====================================================

CREATE TABLE IF NOT EXISTS dtn_historical_packets (
    packet_id TEXT PRIMARY KEY,
    import_batch_id INTEGER NOT NULL,
    source_row_number INTEGER NOT NULL,
    created_utc TEXT NOT NULL,
    crew_id TEXT NOT NULL,
    priority TEXT NOT NULL,
    payload_bytes INTEGER NOT NULL,
    status TEXT NOT NULL,
    retransmit_count INTEGER NOT NULL DEFAULT 0,

    FOREIGN KEY (import_batch_id)
        REFERENCES import_batches(batch_id),

    UNIQUE (import_batch_id, source_row_number)
);

CREATE INDEX IF NOT EXISTS idx_dtn_history_created
ON dtn_historical_packets(created_utc);

CREATE INDEX IF NOT EXISTS idx_dtn_history_priority
ON dtn_historical_packets(priority);


-- =====================================================
-- Permitted countermeasure definitions
-- =====================================================

CREATE TABLE IF NOT EXISTS countermeasures (
    action_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    indication TEXT NOT NULL,
    required_resource TEXT,
    units_per_use INTEGER NOT NULL DEFAULT 0
);


-- =====================================================
-- Available shipboard inventory
-- =====================================================

CREATE TABLE IF NOT EXISTS inventory (
    resource_id TEXT PRIMARY KEY,
    available_quantity INTEGER NOT NULL
        CHECK (available_quantity >= 0)
);


-- =====================================================
-- DTN communication profiles
-- =====================================================

CREATE TABLE IF NOT EXISTS dtn_link_profiles (
    profile_id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    one_way_light_time_sec INTEGER NOT NULL,
    bandwidth_kbps REAL NOT NULL
);


-- =====================================================
-- Live DTN message queue
-- =====================================================

CREATE TABLE IF NOT EXISTS dtn_live_messages (
    message_id TEXT PRIMARY KEY,

    sender TEXT NOT NULL,
    recipient TEXT NOT NULL,

    message_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,

    priority TEXT NOT NULL
        CHECK (priority IN ('CRITICAL', 'HIGH', 'NORMAL', 'LOW')),

    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN (
            'PENDING',
            'IN_TRANSIT',
            'AWAITING_ACK',
            'DELIVERED',
            'FAILED'
        )),

    link_profile_id TEXT,

    created_at_utc TEXT NOT NULL,
    last_attempt_at_utc TEXT,
    delivered_at_utc TEXT,
    acknowledged_at_utc TEXT,
    ack_status TEXT NOT NULL DEFAULT 'PENDING'
    CHECK (ack_status IN ('PENDING', 'LOST', 'RECEIVED')),
    ack_attempt_count INTEGER,

    attempt_count INTEGER NOT NULL DEFAULT 0
        CHECK (attempt_count >= 0),

    max_attempts INTEGER NOT NULL DEFAULT 5
        CHECK (max_attempts > 0),

    last_error TEXT,

    FOREIGN KEY (link_profile_id)
        REFERENCES dtn_link_profiles(profile_id)
);


CREATE INDEX IF NOT EXISTS idx_dtn_live_queue
ON dtn_live_messages(status, priority, created_at_utc);


CREATE INDEX IF NOT EXISTS idx_dtn_live_recipient
ON dtn_live_messages(recipient, status);


-- =====================================================
-- Received messages: duplicate protection
-- =====================================================

CREATE TABLE IF NOT EXISTS dtn_received_messages (
    message_id TEXT PRIMARY KEY,

    sender TEXT NOT NULL,
    recipient TEXT NOT NULL,

    received_at_utc TEXT NOT NULL,

    FOREIGN KEY (message_id)
        REFERENCES dtn_live_messages(message_id)
);


-- =====================================================
-- Delivery acknowledgments
-- =====================================================

CREATE TABLE IF NOT EXISTS dtn_acknowledgements (
    ack_id INTEGER PRIMARY KEY AUTOINCREMENT,

    message_id TEXT NOT NULL UNIQUE,

    acknowledged_by TEXT NOT NULL,
    acknowledged_at_utc TEXT NOT NULL,

    FOREIGN KEY (message_id)
        REFERENCES dtn_live_messages(message_id)
);


CREATE INDEX IF NOT EXISTS idx_dtn_ack_message
ON dtn_acknowledgements(message_id);

-- =====================================================
-- Health alerts
-- =====================================================

CREATE TABLE IF NOT EXISTS alerts (
    alert_id TEXT PRIMARY KEY,
    crew_id TEXT NOT NULL,
    level TEXT NOT NULL CHECK (level IN ('ADVISORY', 'CRITICAL')),
    score REAL,
    driver TEXT,
    indication TEXT,
    recommended_action_id TEXT,
    status TEXT NOT NULL DEFAULT 'OPEN'
        CHECK (status IN ('OPEN', 'ACKNOWLEDGED', 'RESOLVED')),
    action_status TEXT NOT NULL DEFAULT 'NONE'
        CHECK (action_status IN ('NONE', 'PROPOSED', 'VALIDATED', 'REJECTED')),
    detected_at_utc TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    updated_at_utc TEXT,
    dtn_message_id TEXT,

    FOREIGN KEY (crew_id) REFERENCES crew_members(crew_id)
);

CREATE INDEX IF NOT EXISTS idx_alerts_status
ON alerts(status, level, created_at_utc);

CREATE INDEX IF NOT EXISTS idx_alerts_crew
ON alerts(crew_id, status);
