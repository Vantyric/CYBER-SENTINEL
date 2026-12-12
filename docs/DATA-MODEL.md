# Data model

Alembic revision 001 defines the tables. Revision 002 indexes the batch foreign key. [Revision 003](../migrations/versions/003.py) adds import attempts. Inspect [the baseline](../migrations/versions/001.py) for exact nullability and indexes. JSON fields use SQLite JSON or PostgreSQL JSONB. Timestamps used for ordering are fixed-width UTC ISO strings with microseconds. API views expose row IDs and created_at, except rule IDs use their external key.

```mermaid
erDiagram
 USERS ||--o{ ATTEMPTS : submits
 USERS ||--o{ SESSIONS : authenticates
 IMPORTS ||--o{ EVENTS : groups
 EVENTS ||--o{ ALERT_EVENTS : supports
 ALERTS ||--|{ ALERT_EVENTS : references
 INCIDENTS o|--o{ ALERTS : collects
 INCIDENTS ||--o{ INCIDENT_EVENTS : includes
 EVENTS ||--o{ INCIDENT_EVENTS : observed
 INCIDENTS ||--o{ EVIDENCE : receives
```

Event columns index host, occurrence time, severity, source and category. A unique fingerprint protects replay. Alert fingerprints combine a rule ID, version and terminal observation. Link tables enforce event references. Cases deduplicate overlapping event sets. No automatic deletion cascades are exposed.

The model keeps a few small aggregates in their owning JSON documents. These include case tasks and timeline, alert notes and history, and custody entries. Roles are checked constants. Rule versions are stored on rule records and imported definitions use content-derived keys. Assets join by recorded host, indicators by canonical observable. These associations do not guarantee historical ownership or device connectivity.

The database also stores hunts, reports, reviews, lab cards, audit records, per-file analysis and capture metadata. Report snapshots can outlive an alert state. A filesystem blob is referenced only for evidence. Coordinate backups of both stores. There is no general-purpose record deletion API.

A log attempt commits its actor, unique token and metadata before the data transaction. A successful write commits the batch, events, findings, outcome and audit entry together. After rollback a failure is recorded separately if storage is writable. Startup marks stranded synchronous attempts failed. Background imports use verified full-file recovery. A retry references an earlier attempt in JSON and must pass the actor, state and content checks. Attempts cover API ingestion. Direct lab generation uses the pipeline without an API attempt. Transient progress lives in the single application process. The queue keeps private input only until it can confirm a terminal outcome.

## Version 1.0 compatibility

Schema head remains 003. Numeric case membership lives in incident JSON. New reports record internal source IDs for authorization. Legacy cases and legacy reports default to administrator-only access. Evidence stores the optional compact public verification proof, and analysis JSON stores hold flags. Private signing keys, the trusted public key directory and newest external checkpoints remain outside the database. See [ACL](PERMISSION-MATRIX.md), [retention](RETENTION.md) and [signing](SIGNING.md).
