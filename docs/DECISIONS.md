# Architecture decisions

## ADR 01 · One application and one writer
A local analyst needs consistent event, alert and custody updates. The API wraps each write in a transaction and serializes mutations. A single worker simplifies SQLite use. Cross-process writes, a durable job queue and horizontal scaling are outside the supported operating model.

## ADR 02 · Typed search columns and portable metadata
Store common indexed fields on relational rows. JSON retains parser and workflow details without one schema per source. The design borrows category and time separation from [ECS](https://www.elastic.co/docs/reference/ecs). It makes no interchange conformance claim. Text search over JSON has a measured scan penalty. PostgreSQL requires the same expression binding on both sides of grouped JSON projections.

## ADR 03 · Keep suspicious content offline
Only evidence copies persist as original bytes. Uploaded analyzer inputs are bounded, parsed and discarded. YARA uses a literal-only grammar and a disposable subprocess. A hostile native parser still warrants an isolated host. No automated containment or enrichment calls.

## ADR 04 · Reproducibility before prediction
A fixed seed and explicit clock produce inspectable synthetic signals. Statistics run on demand. No external AI, learned decision thresholds or training accuracy claims. A model would require a representative labeled holdout, false-positive budget and a measured benefit.
