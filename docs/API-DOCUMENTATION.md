# Local HTTP API v1

## Local 1.0 additions

Paths include the common `/api/v1` prefix at runtime. Use the same authenticated local session and origin rules as other mutations.

| Route | Contract |
|---|---|
| PATCH /incidents/{id}/access | Replace [manager, editors, readers](PERMISSION-MATRIX.md). The server rechecks source permissions when reading reports, lists, links and exports |
| GET /reports/{id} | The computed newer_evidence flag describes the present source. The stored body remains frozen |
| GET or POST /evidence/{id}/signature | Read current status or attach a signed multipart file of at most 4 MiB. Only valid, trusted packets matching the current receipt persist. See [format](SIGNING.md) |
| POST /retention/preview | Admin only. Send empty JSON, query scope=files or network and optional offset. Returns storage, per-row revision, reasons and preview token |
| POST /retention/{scope}/{id}/hold | JSON enabled boolean and exact revision from preview |
| POST /retention/execute | JSON preview token, selected ids and confirm equal to REMOVE. [One-time review and snapshot](RETENTION.md) |
| POST /lab/seed | Adds the lab in an empty workspace or explicitly upgrades recognized ten-card course data |
| POST /rescan or background import results | See replay for selected context, cap and truncation details in [detection](DETECTION-ENGINE.md) |

Run the service and open [Swagger UI](http://127.0.0.1:8765/docs) or inspect the [OpenAPI document](openapi.json). Paths below start at /api/v1. The schema describes the shared collection endpoints, login, page envelopes and uploads. Individual domain bodies use validated dictionaries with manual field rules in [operations.py](../backend/operations.py). Generated clients need the table below.

| Method and path | Contract |
|---|---|
| GET /health | Database round-trip, no account information |
| POST /login | JSON username and password, Strict HttpOnly session cookie for eight hours |
| GET /me | Identity, role, enabled and lab flag |
| POST /password, /logout | Current and new password under current and password, or end current session |
| GET /overview, /statistics | Integer hours from 1 to 87600. Default 24 |
| POST /ingest?format=ssh | Multipart file. Counts include accepted, rejected, duplicates and alerts |
| POST /ingest/jobs?format=ssh | Multipart file; optional UUID token and retry_of attempt ID. Returns 202 with attempt_id, background, status and stage after durable acceptance |
| GET /ingest/jobs | Latest 25 background jobs owned by the current user, plus total |
| GET /ingest/jobs/{id} | Owner-only status, phase counters and final result. A 202 submission does not mean events are committed |
| POST /ingest/jobs/{id}/cancel | Owner-only cooperative cancellation. Returns 202 when requested, or 409 if completion won the race; poll for the final result |
| POST /network, /files, /evidence | Multipart file. Evidence requires incident_id and source query parameters |
| POST /evidence/{id}/verify, /transfer | Empty JSON for verification or owner string for handoff |
| POST /rules/preview, /rules | kind, definition, source, license. Preview uses synthetic inputs |
| POST /indicators/import | Multipart CSV, JSON array or supported STIX bundle |
| POST /rescan, /lab/seed | Empty JSON. Bounded replay, new course or recognized course upgrade |
| GET /{name}, /{name}/{id} | Page of items plus total, or a detail object |
| GET /export/{name} | Same filters, up to 200 matching rows, 5 captures or 10 reports. format json, csv, html or md. Indicators also accept stix |
| POST /alerts/batch | ids array up to 100 and status. One failed reference rolls back the operation |

Names include attempts, events, alerts, incidents, assets, indicators, files, network, evidence, rules, hunts, reviews, reports, users, audit, imports and lab. GET supports q, hours, since, until, host, source, event_type, severity, status, rule_id, order, page and limit. The default limit is 25, maximum 200. Use zone-aware times. Lower bound inclusive, upper exclusive. Text words combine with AND. Matching field terms such as host:lab-gateway are exact. Recognized fields are allowlisted. Use id:12 to isolate a report before export.

Create an incident by sending this JSON to POST /incidents after substituting alert IDs from the workspace.

```json
{"title":"Synthetic review","alert_ids":[1,2],"tasks":["Confirm clock"],"severity":"high"}
```

PATCH /incidents/{id} accepts status, owner, tasks, decision, lessons, actions and note, plus additive event_ids and alert_ids. PATCH /alerts/{id} accepts status, owner, note, incident_id and severity with a reason. POST /reports takes title, resource and optional target_id. POST /hunts takes title and optional q, host, source, event_type, hours, outcome and notes. POST /assets requires host. POST /users takes username, password and role. See [the runnable demo](../scripts/portfolio_check.py) for a session and multipart example.

Typical errors use detail with HTTP 401, 403, 404, 409, 413, 422, 429 or 503. Responses carry X-Request-ID. Request validation errors omit submitted values. No client-supplied SQL, scripts or arbitrary server paths are accepted.

## Professional workflow

The console uses the saved background job API. See [the complete contract](RELIABLE-IMPORTS.md) for lifecycle, ownership, replay and storage limits. Closing the browser monitor leaves an accepted job running. Upload percentage measures transport bytes only. Phase counters describe the current phase; final accepted, rejected, duplicates and alerts appear after commit. `cancelled` means the job's event transaction was rolled back. Use another token and the same bytes to retry a failed, partial or cancelled attempt. GET responses and cancellation stay available while a job holds the single writer; another mutation, including a new submission, can wait for it.

The synchronous API below is retained for existing clients.

* Send a fresh random UUID in `POST /ingest?format=evtx&token=<uuid>` with multipart field `file`. Poll `GET /progress/{token}` with the same user. Before registration the response can be 404. The response exposes stage, percent, processed and total. Stage percentages estimate work, not time. Read the final response or `GET /attempts` for the exact completed, partial or failed state. An all-rejected batch may return HTTP 200 and a failed state. Request validation before registration can fail without a history row.
* To correct the format, use another token and append `&retry_of=<attempt_id>`. Resubmit the same bytes. Only your own partial or failed attempt is eligible. Changed bytes require a new import. A retry has its own history entry.
* `POST /hunts/{id}/promote` takes `{"event_ids":[1,2],"title":"Review"}`. Choose current results of the saved filters. The server rechecks membership, rejects a stale selection with 409 and stores the criteria on the new case. A hunt may include since, until and severity.
* `PATCH /incidents/{id}` also accepts `completed_tasks` as a subset of the unique task labels. Update both lists together when removing a completed task.
* `GET /evidence/{id}/manifest` downloads a JSON receipt. [Verify it offline](DIGITAL-FORENSICS.md). Read the [STIX limitations](THREAT-INTELLIGENCE.md) before using `GET /export/indicators?format=stix`.

## Corrected exact filters and edits in 1.0.1

For event lists, exact source_ip and destination_ip fields accept equivalent compressed IPv6 and mapped IPv4 spellings in query parameters and field terms. This includes saved hunt promotion. Free text remains a literal search. See [address tests](../tests/test_search_totals.py). Clearing editable optional values now sends an explicit empty value from the [editor](../frontend/src/forms.tsx). Case links and appended notes remain separate operations.

## 1.1 additions

- POST /logout-all with an empty object ends all sessions of the current account. Sign in again. It does not affect another account or change the passphrase.
- GET /overview adds a fixed window_end, a queue_before boundary, aged_active, first_update and first_closure with samples and mean_minutes, indicators, per-rule detections and educational mapping totals. Missing means are null. Elapsed time describes eligible recorded activity only.
- POST /reports adds hunts and reviews. Use title, resource and an optional positive target_id. Hunt reports drop incident_ids. Review snapshots capture supplied observations, without host access. Stored case reports still check their source permissions when read.
- GET /export/{name} accepts page from 1 through 1,000,001. X-Page, X-Page-Size and X-Total-Count describe the bounded filtered data. Stop when page × page size reaches total. Keep filters and ordering unchanged. Pause writes for a consistent series. Each page is authorized separately and each request sees live data. A multi-request download has no snapshot guarantee. Use lang=ar for Arabic HTML report headings. Stored text is preserved. The UI exports the first set. Example for a local signed-in user, `/api/v1/export/events?format=json&page=2&order=asc`.
- The import selectors now include wazuh and osquery. Network accepts classic PCAP and a [PCAPNG subset](NETWORK-ANALYSIS.md). Read [correlation bounds](CORRELATION-ENGINE.md) before increasing history limits.

[Machine-readable API contract](openapi.json) · [All 30 compatibility results](../benchmarks/ultimate/rules.json)
