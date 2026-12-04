# Database and storage
Migrations in `backend/schema` run in numeric order within a transaction. SQLite enables foreign keys, WAL and a busy timeout. The service takes an operating-system lock for its lifetime. One process per data directory recovers interrupted jobs and scheduled captures on startup.

|Relation|Purpose|
|---|---|
|users, sessions, login_limits|Synthetic identity and role, Argon2id password hash, digest of expiring random session token, database-backed login window|
|consents|User, research-consent version and acceptance time|
|devices|Owner, source, credential digest, active and locally managed flags, and last successful device poll time|
|exams|Patient, assigned reviewer, device, placement, mode, expected duration and state|
|recordings|One UUID and digest per examination, byte count, optional explicitly simulated PPG estimate|
|jobs, captures|Durable analysis and virtual-device tasks, retry counts and recovery state|
|analyses|Quality flags, signal previews, optional experimental pulse and inference|
|respiratory_cycles|Reviewer-marked frame interval, quality, versioned inference result and creation time. Repeated requests for the same interval and model share one row.|
|infrared_traces|Optional captured counts as little-endian bytes and a SHA-256 bound to the accepted recording. SQLite transactions and backups include the trace.|
|reviews, audit|Feedback, repeat requests and ordered events with server UTC timestamps|

Original and processed WAVs live under the private data directory. Filenames derive from server-validated UUIDs and a fixed choice of media variant. The service checks ownership or assignment before delivering media or audit records. All receiver state changes for an upload share one write transaction. A retry after a filesystem write and before DB commit may replace an unreferenced file with validated data. A retry after DB commit returns the original acknowledgment for matching bytes. Only accepted recordings enter analysis.

A new demo pairs the synthetic patient with the first seeded reviewer. All sessions bind both parties before recording. A recording for a different device or owner is rejected. Only one open examination per device is allowed. Reviewer text remains part of the local research history. Time displayed by the browser uses the server UTC timestamp converted to the browser locale.

The database and snapshots are unencrypted at the application layer. Restrict local OS access and protect the storage volume. The demo has no automatic expiration of recordings, audit records, exported summaries or archives. Retention and deletion require an operator-controlled policy before collecting any human data.
