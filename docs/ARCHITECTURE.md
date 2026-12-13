# Architecture

One ASGI process hosts a built React console and a versioned HTTP API. Request handlers use a request-scoped SQLAlchemy session. The service commits before returning a successful mutation; `202` for a background import confirms the saved input and attempt, not a committed event batch. One local consumer dispatches the import pipeline to a worker thread. One async lock serializes database writes, so another mutation or job submission can wait behind an active job. Status reads and authenticated cancellation remain available. Use one application worker and stop it before offline operator changes.

RC3 adds the background import path. Its [contract](RELIABLE-IMPORTS.md) describes private saved inputs, full replay after interruption, owner checks and limits. The existing synchronous import route remains available. Cancellation writes a private marker outside the database writer lock; the worker checks it before committing.

```mermaid
flowchart TD
  UI[React console] -->|same origin| API[FastAPI v1]
  API --> Auth[Session and role checks]
  Auth --> R[Actor-bound import attempt]
  R --> Q[Private saved input]
  R --> J[Local job consumer]
  J --> P[Parse and correlate]
  Q --> J
  R --> DB
  P -->|EVTX only| W[One-shot EVTX worker]
  Auth --> C[Cases and custody]
  Auth --> N[Offline analysis]
  N -->|bounded stdin| Y[One-shot YARA worker]
  P --> DB[(SQLite or PostgreSQL)]
  C --> DB
  C --> V[Private evidence directory]
  N --> DB
  CLI[Operator CLI] --> DB
  CLI --> V
  CLI --> S[Offline snapshot with digests]
```

## Data flow

```mermaid
flowchart TD
 A[Authorized bytes] --> B[Size and syntax limits]
 B --> C[Decode and redact]
 B --> T[Durable attempt and saved progress]
 C --> D[UTC fields and fingerprint]
 C --> E[Rejected row count]
 D --> F[Batch and event rows]
 F --> G[Rules and local indicators]
 G --> H[Alert and supporting links]
 H --> I[Analyst review]
 I --> J[Case timeline]
 K[Evidence copy and digest] --> J
 K --> O[Portable manifest and standalone verification]
 J --> L[Report snapshot]
 L --> M[Bounded filtered export]
```

The training generator feeds the same pipeline with documentation addresses. Only its simulated alert clock is backdated to the associated events. Normal imports use the system time for new alerts. See [decisions](DECISIONS.md), [data model](DATA-MODEL.md) and [threat model](THREAT-MODEL.md).

Re-evaluating the same alert identity can add cumulative evidence and a system history entry while preserving analyst decisions. Linked case references update in the same transaction; existing reports remain snapshots. Pending background jobs must finish or be cancelled before a supported offline backup, because pending input files are not included in that format.

## Local release additions

Case policy predicates are applied before SQL pagination and counts. Derived snapshots recheck source grants. The signed receipt format is shared by the external verifier and server. The signer remains an offline tool. Manual retention is serialized through the same application writer as other mutations. It creates a paired snapshot first and commits only eligible analysis rows and audit records together. See the [data model](DATA-MODEL.md).

## 1.1 deployment and trust

The [entity relationship diagram](DATA-MODEL.md) describes the persisted joins. The launcher selects the storage before importing the database module. Per-user machine learning experiments run as separate, explicit, offline commands. The server does not call a model. No publicly hosted path reaches a user's data.

```mermaid
flowchart LR
  Public[GitHub source and static documentation] -->|Download| Local[Private checkout]
  Local --> Setup[First-run launcher]
  Setup --> App[One loopback service]
  Browser[Local browser] --> App
  App --> DB[(SQLite or dedicated PostgreSQL)]
  App --> Vault[Private copies and spool]
  DB --> Snapshot[Stopped workspace snapshot]
  Vault --> Snapshot
```

## Detection pipeline

```mermaid
flowchart LR
  Rows[Accepted normalized rows] --> Identity[Fingerprint and duplicate check]
  Identity --> Window[UTC and bounded history]
  Indicator[Eligible local indicators] --> Correlate
  Window --> Correlate[Rules and ordered correlation]
  Correlate --> Match{Known identity}
  Match -->|New| Create[Finding and links]
  Match -->|Known| Enrich[Preserve decision and add references]
  Enrich --> Commit[One transaction]
  Create --> Commit
```

## Evidence lifecycle

```mermaid
flowchart TD
  Source[Operator holds original] --> Copy[New private copy]
  Copy --> Digest[Strong hashes]
  Digest --> Link[Case and custody receipt]
  Link --> Verify[Verify or transfer]
  Verify --> New[New receipt head]
  New --> Sign[Separate signer]
  Independent[Approved key and latest checkpoint] --> Review
  Sign --> Review[Independent verification]
  Review --> Record[Record status and limits]
```
