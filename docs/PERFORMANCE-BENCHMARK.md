# 1.1.0 · local batch and mixed measurements

[Exact inputs and timings](../benchmarks/ultimate/perf.jsonl) · [Method](../scripts/benchmark_pro.py) · [Writer and storage probe](../benchmarks/ultimate/probe.json)

Apple Silicon, Python 3.13.14, one run per size per engine on the application revision e71b6da. Each mixed follow-up made 100 requests per category with four workers. All 3,200 returned without a counted error. Times are milliseconds. Peak memory measures the application process. The PostgreSQL server is separate.

| Engine | Rows | Rows/s | Parse | Insert | Detection | Database MiB | Peak MiB | Warm p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sqlite | 1000 | 14218.08 | 15.85 | 40.52 | 10.21 | 1.86 | 206.77 | 2.3453 |
| sqlite | 10000 | 22500.98 | 180.93 | 145.98 | 84.4 | 16.27 | 270.56 | 2.8868 |
| sqlite | 100000 | 19081.87 | 1562.13 | 2027.35 | 956.79 | 161.32 | 268.05 | 2.3257 |
| sqlite | 1000000 | 13935.29 | 15536.81 | 28066.73 | 9519.89 | 1612.86 | 272.52 | 2.0437 |
| postgresql | 1000 | 12894.91 | 16.09 | 46.14 | 14.15 | 10.32 | 207.23 | 2.1067 |
| postgresql | 10000 | 18208.04 | 168.58 | 275.04 | 100.8 | 23.51 | 266.08 | 2.4607 |
| postgresql | 100000 | 18036.55 | 1506.0 | 2892.54 | 1089.63 | 159.13 | 268.23 | 2.873 |
| postgresql | 1000000 | 17730.08 | 14960.48 | 29743.32 | 11194.73 | 1515.72 | 266.06 | 9.3276 |

At one million rows the previous maintenance runs measured 13,457.98 and 16,406.76 rows/s respectively. These single observations are sensitive to cache and background work. Some trials shared resources with browser checks. Do not infer a causal improvement, production capacity or a sustained load guarantee. Keep selective filters on large stores and account for serialized writes. Earlier results follow.

---

# Maintenance workload · 13 December 2026

The 9a4b983 backend ran [the dual-engine workload](../scripts/benchmark_pro.py) from 1,000 to 1,000,000 synthetic rows per engine with Python 3.13.14 on Apple M4 Pro. Million-row trials measured 13,458 rows/s on SQLite and 16,407 rows/s on PostgreSQL 17.12. Warm indexed host searches through TestClient had p95 of 2.96 and 11.41 ms over 100 requests each. The separate [SQLite probe](../scripts/local_probe.py) measured a median report write of 279.05 ms during a 5,000-row import and 2.83 ms while idle. This includes request time. Trials shared the machine with other checks and give no sustained capacity guarantee. Earlier measurements follow.

# Professional edition measurements

## Matched local release workload

[Baseline](../benchmarks/stable/before.json) at 3a44299 and [new implementation](../benchmarks/stable/after.json) on the same Apple M4 Pro, 24 GiB, macOS 27.2.1 arm64, Python 3.13.14, Node 24.22.3. Run `uv run --frozen python -m scripts.local_probe` from the project root. To repeat the baseline, launch that same script with an absolute path from a clean 3a44299 source directory. The script chooses its current directory as the import root. Synthetic on-disk SQLite with WAL, FastAPI TestClient, 2,625 starting events, three completed 5,000-row files and three cancelled jobs. Final count 17,625. One module-start through health sample excluding interpreter, lab creation and TestClient import. One first login, six warm logins, six submissions, three writer-contention, commit and cancellation samples, nine each for API reads and idle writes. Report writes overlap imports. They include lock wait, database work and client overhead. Polling samples completion at roughly 5 ms intervals. The first login follows health on a fresh app. These are small observations on one machine.

| API operation, milliseconds | Follow-up | Local 1.0 |
|---|---:|---:|
| app import to health | 295.1 | 257.94 |
| first login | 23.35 | 23.57 |
| warm login | 21.09 | 20.93 |
| submit | 3.21 | 3.32 |
| busy report write | 176.7 | 221.48 |
| submit to commit observed | 286.6 | 289.92 |
| cancel to rollback observed | 21.82 | 21.4 |
| search | 21.43 | 21.44 |
| page | 1.96 | 1.88 |
| case | 1.5 | 1.57 |
| report | 1.33 | 1.51 |
| idle report write | 2.01 | 2.0 |

macOS high-water process memory including TestClient was 261.2 and 262.0 MiB. Largest sampled workspace sizes including journals were 38.7 and 38.9 MiB. Same-input baseline and current writer waits vary with how much processing remains on concurrent submission. The increase is visible in the samples. Cancellation and reads remain responsive on this workload. There is no demonstrated need for a second writer or a change to replay semantics.

**Full browser timing.** [Before](../benchmarks/stable/browser-before.json) and [after](../benchmarks/stable/browser-after.json) use three independent Chromium 160 processes, loopback Uvicorn, and three visits per process. Measure navigation through filling the login form until the first dashboard table row becomes visible. Clear cookies before each repeat. The first visits took 998, 285 and 275 ms versus 282, 180 and 184 ms. Repeated visits ranged from 128 to 165 ms versus 130 to 146 ms. The longest observation did not consistently recur. The API login alone was about 21–24 ms. Machine and browser startup, rendering, local contention and observation scheduling are part of different measurements. The data cannot assign an earlier long delay to a specific cause or establish a general speedup.

## Historical measurements

## Release evidence

Use the measurement file delivered with the [release](https://github.com/Vantyric/CYBER-SENTINEL/releases) and the professional edition report for candidate results. Final measurements are external to the tagged source so the measured commit can be recorded without changing it. The earlier RC1 figures below are historical.

The [professional benchmark](../scripts/benchmark_pro.py) evaluates SQLite and PostgreSQL separately. Run on a clean checkout with no application processes competing for storage. Use a non-root operator and trusted local PostgreSQL binaries. The launcher binds only to 127.0.0.1, uses a random port and password, and removes its temporary cluster after the run. It ignores configured application storage. The SQLite-only command has no server prerequisite.

```sh
git status --short
uv run --frozen python -m scripts.benchmark_pro --engine sqlite --sizes 1000 10000 100000 --commit "$(git rev-parse HEAD)" > ../sqlite-trials.jsonl
uv run --frozen python -m scripts.benchmark_pro --postgres-bin /path/to/trusted/postgresql/bin --sizes 1000 10000 100000 1000000 --commit "$(git rev-parse HEAD)" > ../release-trials.jsonl
```

Output is newline-delimited JSON. Each completed trial is flushed immediately. A full run should have eight records, one per engine and size, each with the intended commit, source digest, environment, raw batch and query samples, and completion assertions. The caller supplies the commit. Compare it independently against the checkout. The script computes a digest over Python modules in backend and scripts plus uv.lock and checks that it remains unchanged inside each commit-labeled trial. Check that the digest is identical across all eight records.

### Workload

* Each trial starts in its own Python process and fresh database. Baseline ingestion uses the same synthetic JSON Lines generator as RC1. It emits one account-change event per thousand observations across 100 hosts. Batches contain up to 10,000 records. Counts, rejected rows, duplicates and expected alerts are checked. Elapsed time covers parsing through commit, excluding data generation, service bootstrap and cluster preparation.
* The first authenticated host search is timed separately. The database was already used for ingestion. This first request measures the initial search path without an OS cache flush. It is not a cold-disk test. Another 100 warm indexed requests each get one page plus the total for a host. The separate text-scan sample searches all records once.
* Four concurrent workers use one authenticated SOC Analyst session in FastAPI TestClient. Each of 100 synchronized rounds starts a detail read, an indexed host search, a saved-hunt write and a 25-row JSON Lines upload. That is 400 requests per database size. Writes pass through the normal server lock. The additional 2,500 synthetic events and 100 hunts are checked separately after the run, together with the audit chain. Each request includes response decoding and count checks. Import latency includes generating its small in-memory file.
* Percentiles use the nearest rank. The results include p50, p95, p99 and all request samples for each worker. The experiment measures contention in a single application process. It excludes browser rendering, network round trips between client and API, independent analyst sessions, background ingestion and long-term load.

### Resource interpretation

The Python process reports CPU seconds and peak resident memory using OS counters. The client core percentage divides ingest CPU time by ingest wall time. SQLite runs inside this process. PostgreSQL server CPU is separate. Where available, operating-system samples report cumulative CPU and summed RSS for client backend processes of the temporary database after ingestion and after mixed load. Shared pages can be counted more than once and background processes are excluded. These two snapshots do not measure peak server memory.

Database sizes are taken before mixed writes. SQLite uses the main file after a WAL checkpoint. PostgreSQL uses pg_database_size for the temporary database, excluding cluster WAL. The script requires at least 8,192 free bytes per planned record plus 512 MiB. Increase space for larger payloads and other workloads. Local synthetic results are workload-specific and do not establish production capacity or an SLA.

---

# Historical RC1 measurements · SQLite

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

## Post-RC3 short search pages

The RC3 search counted every matching row, then fetched the requested page. The follow-up reads the page first. A short first page or a nonempty short final page proves the total. A full page or an empty page past the first still needs COUNT. [Regression tests](../tests/test_search_totals.py) check both the returned rows and the number of queries. A separate count can still see a different snapshot during concurrent writes.

Run `uv run --frozen python -m scripts.search_probe`. To reproduce the baseline run the same script against an isolated checkout at v1.0.0-rc.3. The [before](../benchmarks/follow-up/before.json) and [after](../benchmarks/follow-up/after.json) JSON records identify search.py by digest and include the raw samples. On native arm64 SQLite 3.50.4 in memory, the median of 30 warm calls per shape over 20,000 synthetic rows changed from 6.272 to 3.239 ms for zero substring matches, from 6.288 to 3.264 ms for five and from 0.415 to 0.421 ms for a full indexed page. Each shape had one warm-up. The full-page path retained both statements and showed no speedup. This measures the query helper alone. No PostgreSQL, disk, browser or production throughput estimate follows.
