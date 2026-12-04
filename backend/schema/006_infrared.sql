CREATE TABLE infrared_traces (
    recording_id TEXT PRIMARY KEY REFERENCES recordings(id),
    sha256 TEXT NOT NULL,
    samples BLOB NOT NULL,
    created_at TEXT NOT NULL
);
