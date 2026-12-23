CREATE TABLE IF NOT EXISTS trip_edit_invites (
    trip_id TEXT PRIMARY KEY REFERENCES trips(id) ON DELETE CASCADE,
    session_hash TEXT NOT NULL,
    expires_at INTEGER NOT NULL
);

INSERT OR IGNORE INTO schema_migrations(version, applied_at)
VALUES ('0018_trip_edit_invites', strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
