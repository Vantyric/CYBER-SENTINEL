# Local performance measurements

Run date 2026-12-12 UTC. Host macOS-27.2.1-arm64-arm-64bit-Mach-O, 12 logical CPUs, Python 3.13.14, SQLAlchemy 2.1.10, SQLite 3.50.4 in WAL mode. All runs used disposable local databases and synthetic events. [Raw batch timings, search samples, environment and source hashes](../benchmarks/performance.json) and [benchmark script](../scripts/benchmark.py) are included.

## Workload

Each dataset runs in a separate process. The generator produces JSON Lines for 100 hosts with one account-change event per 1,000 records. Ten built-in event rules are loaded. Validation checks inserted rows, zero rejections and duplicates, exactly one persisted alert per 1,000 events and the count and page length of every search. Input generation, schema migrations and initial rule loading are outside ingest timing. Ingestion includes parsing, deduplication, insertion, correlation and commit in sequential batches of up to 10,000.

| Rows | Elapsed s | Ingest rows/s | Parse rows/s | Insert s | Detect s | Alerts | Alerts/detection s |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.044 | 22,847 | 71,174 | 0.014 | 0.013 | 1 | 75.8 |
| 10,000 | 0.466 | 21,477 | 69,416 | 0.157 | 0.136 | 10 | 73.5 |
| 100,000 | 5.537 | 18,062 | 68,422 | 1.936 | 1.615 | 100 | 61.9 |
| 1,000,000 | 77.422 | 12,916 | 65,385 | 27.343 | 16.749 | 1,000 | 59.7 |

Detection includes retrieving the bounded correlation window and persisting findings. The final column depends strongly on how often the data triggers rules. Total elapsed time also includes commit and other bookkeeping.

## Search latency

Milliseconds, one warm-up operation and 100 sequential timed lookups over 100 host values. Each lookup counts all matches for an indexed host, then returns the first page of up to 25 events in descending event time. Percentiles use nearest ranks. The in-process API timings use an authenticated Viewer session with FastAPI TestClient and include JSON decoding. They exclude login, network transport and rendering. The last column is one separate full-text substring scan for a term present in every event.

| Rows | Core p50 | Core p95 | Core p99 | API p50 | API p95 | API p99 | Text scan |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.172 | 0.181 | 0.204 | 1.529 | 1.749 | 1.827 | 1.45 |
| 10,000 | 0.260 | 0.282 | 0.380 | 1.647 | 1.840 | 1.941 | 8.27 |
| 100,000 | 0.282 | 0.308 | 0.326 | 1.710 | 1.915 | 2.206 | 77.29 |
| 1,000,000 | 0.449 | 0.458 | 0.477 | 1.834 | 1.996 | 2.099 | 792.90 |

## Resources and limits

| Rows | Input MiB | DB MiB | Process peak RSS MiB | Ingest CPU s | CPU as % of one core |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.16 | 1.85 | 195.9 | 0.043 | 97.9 |
| 10,000 | 1.58 | 16.25 | 257.4 | 0.463 | 99.3 |
| 100,000 | 16.00 | 161.27 | 292.8 | 5.352 | 96.7 |
| 1,000,000 | 161.92 | 1612.48 | 303.0 | 69.391 | 89.6 |

DB size is the main SQLite file after requesting a WAL checkpoint. Peak RSS uses the process high-water mark including imports, generation and TestClient. CPU percentage is process CPU time divided by elapsed ingest time. Budget 512 MiB process memory for this lab workload. The script checks for at least 4,096 bytes of free disk per planned event plus 512 MiB before each run. Real records, rule density and concurrent use can substantially raise resource needs.

The measured 100,000-row indexed lookup met the one-second search target. The million-event run demonstrates this exact sequential workload only. It does not characterize sustained ingestion, concurrent analysts, large attachments, PostgreSQL, an unbounded replay, or multi-user capacity. Text scans scale poorly. Prefer indexed host and time filters. For separate browser observations on the smaller training dataset see the UI test evidence under [benchmarks](../benchmarks/).

## Reproduce

Run from the repository root on macOS or Linux with the development dependencies installed. The module ignores DATABASE_URL and sets an ephemeral SENTINEL_DATA path before importing storage code.

```sh
uv run python -m scripts.benchmark --http --sizes 1000 10000 100000 1000000
```

Omit the final size for a smaller run. Each process closes and removes only its temporary benchmark database after printing the JSON result.

The benchmark records its exact module digests. This measurement predates the Viewer report restriction, local statistics endpoint and PostgreSQL aggregate fix. The indexed search and event insert logic are unchanged. Re-run the benchmark for new revisions instead of treating the table as an SLA.
