PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS operators (
    operator_id TEXT NOT NULL,
    country_code TEXT NOT NULL CHECK(country_code IN ('MY','SG')),
    operator_name TEXT NOT NULL,
    PRIMARY KEY (country_code, operator_id)
);

CREATE TABLE IF NOT EXISTS movies (
    movie_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    normalized_title TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(title)
);

CREATE TABLE IF NOT EXISTS venues (
    venue_id INTEGER PRIMARY KEY,
    country_code TEXT NOT NULL CHECK(country_code IN ('MY','SG')),
    operator_id TEXT NOT NULL,
    venue_name TEXT NOT NULL,
    city TEXT,
    address TEXT,
    source_venue_id TEXT,
    FOREIGN KEY(country_code, operator_id) REFERENCES operators(country_code, operator_id),
    UNIQUE(country_code, operator_id, source_venue_id)
);

CREATE TABLE IF NOT EXISTS screenings (
    screening_id INTEGER PRIMARY KEY,
    venue_id INTEGER NOT NULL REFERENCES venues(venue_id),
    movie_id INTEGER NOT NULL REFERENCES movies(movie_id),
    source_session_id TEXT,
    show_datetime TEXT NOT NULL,
    screen_name TEXT,
    format_name TEXT,
    source_url TEXT,
    UNIQUE(venue_id, source_session_id, show_datetime)
);

CREATE TABLE IF NOT EXISTS collection_runs (
    run_id INTEGER PRIMARY KEY,
    country_code TEXT NOT NULL,
    operator_id TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    screenings_seen INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    source_notes TEXT
);

CREATE TABLE IF NOT EXISTS screening_snapshots (
    snapshot_id INTEGER PRIMARY KEY,
    screening_id INTEGER NOT NULL REFERENCES screenings(screening_id),
    run_id INTEGER REFERENCES collection_runs(run_id),
    collected_at TEXT NOT NULL,
    listing_status TEXT NOT NULL DEFAULT 'unknown',
    booking_status TEXT NOT NULL DEFAULT 'unknown',
    capacity INTEGER,
    available_seats INTEGER,
    sold_seats INTEGER,
    sales_basis TEXT,
    raw_source_reference TEXT,
    notes TEXT,
    CHECK(capacity IS NULL OR capacity >= 0),
    CHECK(available_seats IS NULL OR available_seats >= 0),
    CHECK(sold_seats IS NULL OR sold_seats >= 0)
);

CREATE TABLE IF NOT EXISTS ticket_prices (
    price_id INTEGER PRIMARY KEY,
    screening_id INTEGER NOT NULL REFERENCES screenings(screening_id),
    snapshot_id INTEGER REFERENCES screening_snapshots(snapshot_id),
    ticket_type TEXT NOT NULL,
    face_value REAL,
    booking_fee REAL,
    currency TEXT NOT NULL CHECK(currency IN ('MYR','SGD')),
    observed_at TEXT NOT NULL,
    source_reference TEXT,
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_screenings_show_datetime ON screenings(show_datetime);
CREATE INDEX IF NOT EXISTS idx_snapshots_screening_time ON screening_snapshots(screening_id, collected_at);
CREATE INDEX IF NOT EXISTS idx_runs_operator_time ON collection_runs(country_code, operator_id, started_at);
