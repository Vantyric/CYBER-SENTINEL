# Code walkthrough | Follow one import

Start at the repository root. Keep [the six SSH lines](../../sample-data/log-ssh.txt) and [the captured result](../../benchmarks/portfolio-check.txt) side by side. The numbers in the result are local database IDs. The same demonstration in a different database can allocate different IDs.

## 1. From a file picker to a transaction

- In [pages.ts](../../frontend/src/pages.ts), `route` maps a hash to a known page and URL parameters. [views.tsx](../../frontend/src/views.tsx) assembles search filters. The `Editor` in [forms.tsx](../../frontend/src/forms.tsx) sends the selected file in a multipart request to `/api/v1/ingest?format=ssh`.
- [lib.ts](../../frontend/src/lib.ts) handles requests, response errors and expired sessions. The server's same-origin session cookie travels with the request.
- In [main.py](../../backend/main.py), read `perimeter`, `principal` and `ingest` in order. The middleware checks the request envelope. [auth.current and authorize](../../backend/auth.py) resolve the ticket and enforce server permissions.
- Follow [db.session](../../backend/db.py) to see where commit, rollback and cleanup of pending evidence files occur. The writer lock serializes mutations within one application process only.

## 2. From raw lines to distinct events

[parsers.parse](../../backend/parsers.py) bounds inputs. Trace a failed SSH record through `_line` and `_record`. Notice UTC conversion, selected secret filtering, normalized host, username, source IP and the fingerprint. An input event ID can differ from the integer primary key.

[pipeline.ingest](../../backend/pipeline.py) computes the source SHA-256, deduplicates records, creates or reuses an import record, and inserts new events in batches. Timing fields are returned alongside accepted, rejected and duplicate counts. The second identical upload in the example produces zero new alerts because there are no new rows.

## 3. From events to findings

Read `pipeline.correlate` and then [engine.detect](../../backend/engine.py). Identify the database selection limit before reading the Python loop. In the loop, the group key combines host, client address and username. A timestamp-ordered queue makes the five-minute threshold and the following ten-minute success check inspectable.

The nested `emit` function retains event IDs and a readable reason. Its identity includes rule ID, rule version and trigger fingerprint. The pipeline stores each finding as an Alert plus rows in the alert_events table. Follow grouped observations with the [detection tests](../../tests/test_engine.py).

## 4. From overlapping findings to a case

In [operations.link](../../backend/operations.py), the first alert contributes five event references and the second contributes four. Their union contains six. Notice both the foreign-key relationships and the timeline entries. Alert updates preserve owner, priority and status history. Case edits record notes and decisions.

An evidence attachment follows `upload` → `custody` → `verify`. The payload lives outside SQL under a generated name. A saved incident report contains evidence references and digests. [search.clean and render](../../backend/search.py) strip selected nested fields and encode the chosen file format. Exported text can still be sensitive.

## 5. Other paths worth tracing

| Start here | Trace | Question to answer from the code |
| --- | --- | --- |
| [dashboard.tsx](../../frontend/src/dashboard.tsx) | `search.overview` → series, sources and severity | Which metrics use the selected time window? |
| [search.py](../../backend/search.py) | `search` → allowed fields → SQLAlchemy expressions | How does `host:lab-gateway` differ from free text? |
| [analysis.py](../../backend/analysis.py) | `pcap` → `_frame` → `_metadata` | Why are payloads and DNS names absent? |
| [yara_worker.py](../../backend/yara_worker.py) | `scan` → grammar validation → native compiler | What happens when the syntax or resource limit is exceeded? |
| [intelligence.py](../../backend/intelligence.py) | `stix_observables` and `spikes` | Why do imported STIX observables begin inactive, and what makes a count worth reviewing? |
| [lab.py](../../backend/lab.py) | `generate` → `seed` → real import and case operations | What do a fixed anchor and seed reproduce? |
| [cli.py](../../backend/cli.py) | `save`, `recover` → [backup.py](../../backend/backup.py) | Which files belong to an offline SQLite snapshot? |
| [portfolio_check.py](../../scripts/portfolio_check.py) | Fresh workspace → authenticated requests → receipt comparison | Which assertion would detect a broken event link? |

Run `uv run python -m scripts.portfolio_check` to repeat the path without writing to the configured analyst database.

## Trace a retry and a case

Read [importer.ts](../../frontend/src/importer.ts), then [imports.run](../../backend/imports.py). Find the commit before parsing, the commit with audit and the rollback. Pause at the callback in a test to see why a second request can observe progress. Follow [operations.promote](../../backend/operations.py) to the selected-ID query in [search.py](../../backend/search.py). Compare the copy of saved criteria to the mutable time window. Finish by tracing [the manifest verifier](../../scripts/verify_evidence.py) without starting the API.
