CREATE TABLE IF NOT EXISTS sources (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    url        TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS metrics (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id  INTEGER NOT NULL REFERENCES sources(id),
    name       TEXT NOT NULL,
    unit       TEXT,
    UNIQUE(source_id, name)
);

CREATE TABLE IF NOT EXISTS measurements (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_id  INTEGER NOT NULL REFERENCES metrics(id),
    value      REAL NOT NULL,
    measured_at TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_meas_metric_time
    ON measurements(metric_id, measured_at);

CREATE TABLE IF NOT EXISTS thresholds (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_id   INTEGER NOT NULL REFERENCES metrics(id),
    min_value   REAL,
    max_value   REAL,
    notify_email TEXT,
    notify_telegram TEXT,
    enabled     INTEGER DEFAULT 1
);