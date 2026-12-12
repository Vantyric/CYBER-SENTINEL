# Local HTTP API v1

Run the service and open [Swagger UI](http://127.0.0.1:8765/docs) or inspect the [OpenAPI document](openapi.json). Paths below start at /api/v1. The schema describes the shared collection endpoints, login, page envelopes and uploads. Individual domain bodies use validated dictionaries with manual field rules in [operations.py](../backend/operations.py). Generated clients need the table below.

| Method and path | Contract |
|---|---|
| GET /health | Database round-trip, no account information |
| POST /login | JSON username and password, Strict HttpOnly session cookie for eight hours |
| GET /me | Identity, role, enabled and lab flag |
| POST /password, /logout | Current and new password under current and password, or end current session |
| GET /overview, /statistics | Integer hours from 1 to 87600. Default 24 |
| POST /ingest?format=ssh | Multipart file. Counts include accepted, rejected, duplicates and alerts |
| POST /network, /files, /evidence | Multipart file. Evidence requires incident_id and source query parameters |
| POST /evidence/{id}/verify, /transfer | Empty JSON for verification or owner string for handoff |
| POST /rules/preview, /rules | kind, definition, source, license. Preview uses synthetic inputs |
| POST /indicators/import | Multipart CSV, JSON array or supported STIX bundle |
| POST /rescan, /lab/seed | Empty JSON. Bounded replay or seed an empty workspace |
| GET /{name}, /{name}/{id} | Page of items plus total, or a detail object |
| GET /export/{name} | Same filters, up to 200 matching rows. format json, csv, html or md |
| POST /alerts/batch | ids array up to 100 and status. One failed reference rolls back the operation |

Names include events, alerts, incidents, assets, indicators, files, network, evidence, rules, hunts, reviews, reports, users, audit, imports and lab. GET supports q, hours, since, until, host, source, event_type, severity, status, rule_id, order, page and limit. The default limit is 25, maximum 200. Use zone-aware times. Lower bound inclusive, upper exclusive. Text words combine with AND. Matching field terms such as host:lab-gateway are exact. Recognized fields are allowlisted. Use id:12 to isolate a report before export.

Create an incident by sending this JSON to POST /incidents after substituting alert IDs from the workspace.

```json
{"title":"Synthetic review","alert_ids":[1,2],"tasks":["Confirm clock"],"severity":"high"}
```

PATCH /incidents/{id} accepts status, owner, tasks, decision, lessons, actions and note, plus additive event_ids and alert_ids. PATCH /alerts/{id} accepts status, owner, note, incident_id and severity with a reason. POST /reports takes title, resource and optional target_id. POST /hunts takes title and optional q, host, source, event_type, hours, outcome and notes. POST /assets requires host. POST /users takes username, password and role. See [the runnable demo](../scripts/portfolio_check.py) for a session and multipart example.

Typical errors use detail with HTTP 401, 403, 404, 409, 413, 422, 429 or 503. Responses carry X-Request-ID. Request validation errors omit submitted values. No client-supplied SQL, scripts or arbitrary server paths are accepted.
