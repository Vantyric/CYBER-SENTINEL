# Reliable local imports and late evidence

This contract covers **v1.0.0**, continuing the RC3 queue model. Consult [test results](TEST-RESULTS.md) and the release receipt for evidence tied to a particular commit.

The implementation is in [jobs.py](../backend/jobs.py), [the HTTP routes](../backend/main.py), [the ingestion pipeline](../backend/pipeline.py) and [the browser import client](../frontend/src/importer.ts). The synchronous `/api/v1/ingest` route remains available for existing clients. The Events import dialog uses the background job route described here.

## What acceptance means

The server saves the authorized input in a private local queue and records its owner, format, byte count and SHA-256 before returning `202 Accepted`. The response contains `id` and `attempt_id` for subsequent requests. Acceptance confirms a registered job; it does not confirm committed events or successful detection. Keep that identifier and check the final status.

There is one application process and one database writer. A local consumer processes one job at a time. While a job owns the writer lock, other database mutations, including submission of another job, may wait. A browser can therefore finish sending bytes and still be waiting for acceptance. Status reads and authenticated cancellation remain available. This is not a multi-worker ingestion service.

## HTTP contract

Use an authenticated same-origin session. Both Administrator and SOC Analyst can import. Each background job belongs to its submitting account: its detail, listing and cancellation routes do not grant another account access merely because that account also has an import role. The worker checks that the owner is still enabled and authorized before processing a recovered job.

| Method and route | Request | Response or behavior |
|---|---|---|
| `POST /api/v1/ingest/jobs` | Multipart `file`; query `format`, optional UUID `token`, optional `retry_of` | `202` with a registered job. A reused token is rejected. |
| `GET /api/v1/ingest/jobs` | Current session | Up to the latest 25 background jobs for that owner, with the owner's total count. |
| `GET /api/v1/ingest/jobs/{id}` | Identifier returned on acceptance | Durable result plus the available current or saved progress. |
| `POST /api/v1/ingest/jobs/{id}/cancel` | Authenticated same-origin request | `202` requests cancellation; wait for the final `cancelled` result. |

Unauthorized roles receive `403`; a job belonging to another account is unavailable as `404`. Invalid file limits or formats are rejected, normally with `422`. Retry/token conflicts and cancellation after completion return `409`. Queue capacity returns `429`. A storage failure can return `503`. If acceptance or the final outcome cannot be confirmed because a connection failed, consult import history before sending the file again.

The following requests assume an existing private session cookie jar. Set `SENTINEL_JOB_ID` to the identifier actually returned by the first request. Do not put the cookie jar in the repository.

```sh
curl --cookie "$SESSION_COOKIE_JAR" \
  --form 'file=@sample-data/log-ssh.txt' \
  'http://127.0.0.1:8765/api/v1/ingest/jobs?format=ssh'

curl --cookie "$SESSION_COOKIE_JAR" \
  "http://127.0.0.1:8765/api/v1/ingest/jobs/$SENTINEL_JOB_ID"

curl --cookie "$SESSION_COOKIE_JAR" \
  --header 'Content-Type: application/json' --data '{}' \
  "http://127.0.0.1:8765/api/v1/ingest/jobs/$SENTINEL_JOB_ID/cancel"
```

## State, stages and counts

| Status | Meaning |
|---|---|
| `queued` | Registered for processing, including a recoverable interrupted job awaiting replay. |
| `running` | Parsing, normalizing, storing or detecting; stage counters are provisional. |
| `cancelling` | A cancellation signal was saved. The worker has not yet confirmed its final outcome. |
| `completed` | Valid processing finished and the transaction committed, with no rejected records. A replay may consist entirely of duplicates. |
| `partial` | Valid or duplicate records were found alongside rejected records. The valid subset may have committed. Review the errors. |
| `failed` | The attempt did not produce a successful result. Read its error and history before retrying. |
| `cancelled` | The worker confirmed cancellation, or startup recovered its saved cancellation marker. No event batch from that cancelled execution was committed. |

Upload progress measures bytes sent by the browser. Server stages are `parsing`, `normalizing`, `storing` and `detecting`; their percentages are estimates, not elapsed-time predictions. The browser presents server processing without treating those estimates as an exact completion bar. Progress checkpoints save the stage and counts when the stage changes or at bounded intervals; they contain no log records. Polling can display a last known state during a connection outage.

`processed` and `total` describe the current stage and may change meaning between stages. The storing stage counts new rows, while final totals combine `accepted`, `duplicates` and `rejected`. `accepted` is newly inserted events; `duplicates` is already represented records; `rejected` is invalid rows or a rejected empty input. `alerts` counts newly created alerts, not updates to an existing alert's evidence. A final `percent: 100` also occurs for failure or cancellation and must always be read with `status`.

## Private storage and capacity

Saved jobs use `SENTINEL_DATA/pending-imports`, outside the served frontend directory. Filenames derive from validated UUIDs. The implementation requests directory mode `0700` and file mode `0600` on POSIX systems, uses private temporary files and atomic replacement, rejects unsafe saved-input types and verifies the input SHA-256 before processing or replay.

The saved `.input` contains the **original uploaded bytes before normalization and redaction**. It is not encrypted by the application. Protect the OS account and storage, sanitize input before uploading, and keep the data directory outside Git. A queue file is not an independently signed forensic exhibit. Retain an authorized original separately when evidence provenance matters.

Current limits are:

- A nonempty input of at most **10 MiB**, with the existing decoder limit of **20,000 records** per batch.
- At most **eight pending background jobs** across the workspace. Saved-input count and directory size also enforce a bounded disk quota: eight input limits plus small checkpoint overhead.
- At most **three automatic restart replays** of an interrupted execution. Merely reopening an unstarted queued job does not itself consume that interruption allowance.

Terminal jobs normally remove their saved input, progress and cancellation files. Cleanup can be deferred after a storage error and is retried at startup. If the durable outcome cannot be established, the input is retained for recovery rather than discarded. Retained files may consume queue quota. Do not manually remove pending files or edit attempt rows to bypass the limit.

## Cancellation, interruption and retry

Cancellation saves a local marker before reporting acceptance and sets the worker's cancellation signal. It deliberately bypasses the database writer lock while retaining authentication, ownership and request-origin checks. The worker checks cancellation at stage boundaries and before commit. An already running parser or detector may need to finish its bounded step before cancellation is acknowledged.

The worker rolls back the event transaction on confirmed cancellation or interruption. Graceful shutdown waits for the worker to stop and marks interrupted work for replay. A crash can leave a running attempt; startup verifies its saved bytes and requeues it, subject to the restart limit. A saved cancellation marker takes precedence over replay. A missing, altered or unusable input, or exhausted restart allowance, leads to a failed attempt requiring an explicit retry with the original file.

Recovery is **full replay of the saved input**, with normal fingerprint deduplication. There is no byte-offset checkpoint, resumable network upload or mid-file continuation. A committed final result remains authoritative and is not replayed merely because the client lost its connection. The same atomicity limitation applies as elsewhere in the application: a database and filesystem do not provide a single cross-device transaction, so outcome checks and recovery are necessary.

An explicit retry creates a new attempt linked by `retry_of`. It requires the same owner, identical input SHA-256 and a prior `failed`, `partial` or `cancelled` attempt. The format may be corrected while keeping the bytes unchanged. Editing the file requires a new import rather than claiming a retry of the old bytes. Retrying a partial import preserves already committed rows through normal deduplication. A completed attempt cannot be retried through `retry_of`.

## Using the console

1. Open **Events → Import logs**, choose the actual format and select the authorized file. Wait for the server to return the import identifier; a completed upload alone is insufficient.
2. Review the current stage and final accepted, duplicate, rejected and alert counts. Inspect rejected-record descriptions before retrying a partial or failed attempt.
3. Use **Continue in background** to close the monitor. Closing the dialog, reloading the page or losing the browser connection does not cancel the server job.
4. Return through **Settings → Import history** to inspect or follow the recorded attempt. Sign in again if the session expired. Only the original submitting account can follow or cancel that job through its owner-specific routes.
5. Use **Cancel import** when cancellation is intended and wait for `cancelled`. A failed cancellation request or stopped upload is not confirmation of server cancellation. If the job finished first, refresh its final result.

## Late observations and cumulative alert evidence

Correlation still uses the bounded event context described in [the detection contract](DETECTION-ENGINE.md). When replay produces an existing alert identity with newly supporting event IDs, the pipeline adds those references and preserves the earlier supporting records. For example, a later-arriving login can be closer to an already observed account change than the login originally available to the detector.

An enriched alert has `evidence_policy: cumulative`. Its `event_ids` are the accumulated observations that supported that same alert across evaluations; they are not a claim that every retained observation belongs to the latest matching window. A system history entry records the previous IDs, newly added IDs, matching IDs for that replay and the matching occurrence bounds. The alert's displayed occurrence bounds cover retained support.

The pipeline keeps the existing status, owner, severity, notes, creation time and analyst history. A linked case receives the new event references and explicit timeline entries without being reopened or changing its recorded decision. Repeated replay with no added evidence does not create duplicate links or another enrichment entry. The same transaction protects the evidence links, case update and audit entries.

Previously generated reports remain unchanged snapshots. Review the enriched case and generate a new report if its updated evidence should be shared. This policy does not withdraw historical alerts automatically, prove equivalence for every possible batch ordering or remove the existing correlation limits. Analysts must review new context and decide whether an earlier conclusion should change.

## Backups and operator changes

Both SQLite and PostgreSQL snapshot and restore paths reject background attempts in `queued`, `running` or `cancelling` states. The private pending-input directory is not part of the application backup format. A backup must not silently omit bytes required to finish a pending attempt.

Finish or cancel pending jobs and confirm their terminal statuses **before** stopping the service for backup. Stopping during a job can leave recoverable queued work; in that case reopen the original workspace, let it finish or cancel it, confirm the result, and stop again. Follow the [restore guide](RESTORE-GUIDE.md) for the database and evidence together. Never erase an interrupted job merely to make a backup command proceed.

The relevant executable contracts are [job API tests](../tests/test_import_jobs.py), [commit-failure tests](../tests/test_import_commit_failures.py), and [late-evidence tests](../tests/test_late_events.py). Their presence documents intended behavior; validation results must be checked for the actual commit and environment in use.

### Recovery order and progress compatibility

Startup commits the recovered attempt states and audit entries before removing terminal or orphaned inputs. If this commit fails, startup fails and the required files remain for the next run. Unknown outcomes retain their saved input. The legacy token progress endpoint reflects the owner's background stages, including queued and cancelled. Use the job endpoint for its complete terminal status. An invalid receipt, conflicting identifiers or a server-side failure during acceptance leaves the browser uncertain until history can be checked.

## Connection loss and limited storage checks

On a disposable PostgreSQL cluster, [the disconnection drill](../scripts/postgres_disconnect.py) closed the psycopg client connection with six uncommitted events. No partial rows remained, one retry committed six events and replay counted six duplicates. This exercises a real client disconnect before commit. Lost commit acknowledgements are separate injected SQLite tests. Synthetic operating-system errors reproduce out-of-space, denied and failed atomic queue writes, including a checkpoint failure after processing began. No host volume was filled. See [checks](TEST-RESULTS.md).

Authorization of an accepted job belongs to its original account. Work on shared observations can enrich a case through system detection. It does not grant the submitter access to that case, its timeline, attachments or reports. Transfers and case report reads are synchronous and rechecked under the current grant policy.
