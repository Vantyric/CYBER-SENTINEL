# Interview guide

Use these prompts after running the code. Describe the project as Codex-assisted and distinguish what you personally practiced from what you reviewed. The strongest demonstration is a prediction about a small input followed by a check against the actual output.

## System design

**Why a modular monolith?**  
A single local service keeps a login, an import, its detections and its case references in one deployment. SQLAlchemy provides a common transaction boundary. The tradeoff is contention during long imports. A process-local lock does not coordinate multiple workers. Before scaling, test shared transaction isolation, move long work to a bounded queue and define retries and idempotency.

**Which data belongs in columns?**  
Frequent filters and joins benefit from indexed fields such as event time, source and host. Source-specific fields stay in a JSON document. The storage layer selects JSONB for PostgreSQL. Broad substring searches over serialized JSON are expensive. Explain this using the [benchmark workload](../PERFORMANCE-BENCHMARK.md), including its warm-up, local test client, page size and synthetic data mix.

**Why do alert and event counts differ?**  
A threshold aggregates multiple observations. Two rules may share the same records and a rule may suppress repeated triggers. A case deduplicates event IDs. The [recorded exercise](../../benchmarks/portfolio-check.txt) demonstrates five references plus four references yielding six independent rows.

## Analyst workflow

**How does the dashboard handle time?**  
The backend creates 24 buckets over the chosen window. Events use occurrence time and alerts use creation time. Seeded alert dates simulate historical activity. Totals such as inventory and active incidents have broader scope. The browser formats timestamps for the local time zone. Check UTC when reconstructing an incident.

**What happens when one line is malformed or the upload repeats?**  
Line-oriented parsing counts individual errors and returns a bounded sample. Invalid whole-file structure can reject the import. The pipeline fingerprints both the source and normalized records, checks for existing rows and only inserts new ones. Replaying the sample after a successful import creates no second case or new alerts. Truly identical observations with no upstream identifier remain ambiguous.

**What does the authentication detector actually prove?**  
CS-001 groups five failures within five minutes by account, source IP and host. CS-002 requires a later successful sign-in and at least three earlier failures within ten minutes. The first is a burst, the second a sequence. Confirm account ownership and expected client behavior independently. Late records can change the available context and replay is bounded.

**How do Sigma and YARA differ here?**  
Sigma selections operate on normalized event fields. Named selections combine through a restricted Boolean grammar. YARA inspects supplied bytes in a resource-limited subprocess using one to eight bounded ASCII literals per rule. A literal match is a review signal. Explain one rejected operation for each using the [detection guide](../DETECTION-ENGINE.md) and [file guide](../DIGITAL-FORENSICS.md).

**What does ATT&CK coverage measure?**  
The dashboard gathers distinct technique identifiers annotated on enabled rules. A label connects a condition to a possible behavior. Measuring detection efficacy would require held-out positive and negative cases, observed false positives, a known population and a declared evaluation protocol.

**How do indicators, hunts and assets fit together?**  
The detector checks relevant fields against active, unexpired local indicators. A hunt stores bounded filters and analyst notes. Open a matching observation to inspect its host or start a case. The asset record describes inventory and last observed events. No background reachability check takes place.

**How do you investigate a packet capture?**  
Start with supported link type, frame count, duration and protocol distribution. Inspect directions, timestamps and ports. The demo uses six synthetic frames. Truncated previews, fragmented packets and missing stream context limit conclusions. DNS metadata alone says nothing about execution.

**How should an analyst handle a reported configuration issue?**  
An imported setting needs a source, a finding grounded in the submitted value and an owner who can confirm current state. The local review function records recommendations. It cannot inspect the actual control or apply a change. Document the decision and reassess with newly authorized evidence.

## Security and trust

**How is a session protected?**  
Passwords use Argon2 through the configured library. A random opaque session token is returned in an HttpOnly, SameSite Strict cookie. The database holds the token digest and an expiry. Requests check that the account remains enabled. Password changes revoke tickets. The local service relies on loopback access. Review transport and origin assumptions before considering any network deployment.

**How would you test permissions?**  
Build a minimal matrix across route, operation and role. Test a denied write and a denied read directly against the authenticated API. Also inspect exports and derived reports. The current workspace is shared across authorized users and does not implement per-tenant isolation.

**How strong is the chain of custody?**  
Verification checks the current file against the stored digest and reconstructs the previous-hash chain. The application tracks receipt, transfers and checks. A storage administrator could rewrite and recompute an unkeyed chain. Independent signed receipts and protected off-host records would raise assurance. Preserve the original separately.

**What could leak through a report?**  
The export cleaner excludes selected raw fields and the renderer escapes HTML or guards spreadsheet formula prefixes. Usernames, timestamps, free-text notes and client addresses may still reveal private context. Inspect the exact exported file before sharing. Reports are saved snapshots. Generate a new one after changing the case.

## Testing and recovery

**What would you show if the browser failed?**  
Use `uv run python -m scripts.portfolio_check` and explain its temporary SQLite database, random test account and local API calls. Point to [the browser suite](../../frontend/e2e/console.spec.ts) separately. A passing API exercise alone cannot establish keyboard navigation or responsive behavior.

**How do you restore an investigation?**  
Distinguish a Git source bundle from the runtime database and evidence. The offline SQLite snapshot stores the database and referenced evidence files with digest checks, omits active sessions and restores into a new directory. Protect that backup separately from the public repository. Verify the case count and one evidence digest after recovery.

**What is the experimental statistics check?**  
[The statistical helper](../../backend/intelligence.py) compares a final event count with a baseline median from earlier buckets. It uses three scaled median absolute deviations, with a minimum margin of five events. A value strictly above the threshold invites review. A daily usage cycle, small baseline or incomplete bucket can distort this comparison. The helper does not train a classifier or raise an incident.

**Where would machine learning help?**  
Start by measuring whether manual prioritization misses relevant findings. Build independently labeled development and test sets, prevent near-duplicate leakage and compare false positives and review time against existing rules. No model performance should be inferred from the training generator or one synthetic benchmark.

## Questions to practice on the candidate

**Can a retry create duplicates?** Compare the two attempt IDs, shared file digest and event fingerprints. Within-file ordinals preserve repeated identical lines. Across files without stable IDs identical records can collapse. Explain why this is weaker than source offsets.

**How do you know a restored case is usable?** Open [the PostgreSQL drill](../../benchmarks/postgres-recovery.json). Trace the link rows, two role checks, eleven evidence digests and invalidated session. Rehearse the damaged archive path in a disposable environment. A matching local digest alone cannot prove who acquired a file.

**Which database is faster?** Name the workload, size and percentile first. Contrast the indexed host filter and one substring scan. Four clients overlap but writes serialize. Show the raw release measurements and explain what a 100-sample p99 leaves uncertain. Do not present a production capacity estimate.
