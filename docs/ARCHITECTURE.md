# Architecture

One ASGI process hosts a built React console and a versioned HTTP API. Synchronous FastAPI handlers use a request-scoped SQLAlchemy session. The service commits before returning a successful mutation. One async lock serializes writes in that process. Use one worker and stop it before offline operator changes.

```mermaid
flowchart LR
  UI[React console] -->|same origin| API[FastAPI v1]
  API --> Auth[Session and role checks]
  Auth --> P[Parse and correlate]
  Auth --> C[Cases and custody]
  Auth --> N[Offline analysis]
  N -->|bounded stdin| Y[One-shot YARA worker]
  P --> DB[(SQLite or PostgreSQL)]
  C --> DB
  C --> V[Private evidence directory]
  N --> DB
  CLI[Operator CLI] --> DB
```

## Data flow

```mermaid
flowchart TD
 A[Authorized bytes] --> B[Size and syntax limits]
 B --> C[Decode and redact]
 C --> D[UTC fields and fingerprint]
 C --> E[Rejected row count]
 D --> F[Batch and event rows]
 F --> G[Rules and local indicators]
 G --> H[Alert and supporting links]
 H --> I[Analyst review]
 I --> J[Case timeline]
 K[Evidence copy and digest] --> J
 J --> L[Report snapshot]
 L --> M[Bounded filtered export]
```

The training generator feeds the same pipeline with documentation addresses. Only its simulated alert clock is backdated to the associated events. Normal imports use the system time for new alerts. See [decisions](DECISIONS.md), [data model](DATA-MODEL.md) and [threat model](THREAT-MODEL.md).
