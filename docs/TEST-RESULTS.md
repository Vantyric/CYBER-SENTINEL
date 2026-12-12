# RC3 validation · 12 December 2026

## Native rerun and fixes

Apple M4 Pro, 24 GiB, macOS 27.2.1 arm64, Python 3.13, Node 24. No Scapy discovery overrides. The [unaltered handoff rerun](../benchmarks/rc3/original.txt) reproduced 287 Python and 23 Vitest passes. The following records cover the subsequent RC3 implementation. The [release assets](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.0.0-rc.3) record independent PR and main job IDs and the clean rebuild at the merge SHA.

| Check | Local result and scope |
|---|---|
| [Preflight](../benchmarks/rc3/preflight.txt) | Ruff, 299 Python tests, 90% statement coverage, isolated portfolio demo, ESLint, 29 Vitest tests, TypeScript and production build. Starlette TestClient deprecation remains. The separate workers and standalone database drill are outside the tracer |
| [Process interruption](../tests/test_import_process.py) | A child exits at correlation after insertion in disposable SQLite. No partial rows survive. Two subsequent startups yield exactly six events, two alerts and nine links with one replay |
| [PostgreSQL smoke](../benchmarks/rc3/postgres.txt) | PostgreSQL 17.12 JSONB, migration 003, background duplicates and cancellation during a paused real database transaction. Reads saw no uncommitted events, all counts rolled back and audit remained valid |
| [Snapshot drill](../benchmarks/rc3/recovery.json) | Real PostgreSQL snapshot and restore refusals for queued, running and cancelling. Rehashed 19 table projections, checked 11 vault files, links, session invalidation, role enforcement and ID allocation |
| [Playwright](../benchmarks/rc3/ui1.txt) | Chromium and WebKit each ran four server workflows and one mocked job lifecycle. Includes keyboard follow after reload, failed format and retry, EVTX, case and report, Arabic light RTL, English dark, seven dashboard widths and desktop axe checks for 14 sections |
| [Additional Chromium drill](../benchmarks/rc3/lifecycle.txt) | Real HTTP job on disposable SQLite. A test-only barrier paused correlation after insertion. Closed the monitor, reloaded, followed via keyboard, used Playwright offline mode, reconnected and cancelled. Counts are events, alerts, imports. No response was mocked. See [offline](../screenshots/import-offline.png) and [cancelled](../screenshots/import-cancelled.png) views |

Run the [standard commands](../README.md) in a disposable workspace, [Playwright recipe](../benchmarks/ui-review.md), [PostgreSQL smoke script](../scripts/postgres_smoke.py) and [recovery drill](RESTORE-GUIDE.md). The preflight run is a sample, not a latency benchmark. An unusually slow initial Chromium sign-in completed within the existing timeout. A second complete browser run also passed. Linux CI runs Firefox against Compose. Native Apple Silicon Docker was unavailable. No Windows, WSL2, physical network fault, manual screen-reader assessment or PostgreSQL connection-loss test. Lost COMMIT acknowledgements are simulated with SQLite.

## Handoff history · Linux before the Mac rerun

The following results and blockers describe only the supplied development snapshot at 716b438.

The RC3 local suite passed **287 Python tests with 90% statement coverage** and **23 Vitest tests**. Ruff, ESLint, TypeScript and the production build passed. No dependencies were upgraded. The package version alone advances to `1.0.0-rc.3`.

| New verification | Scope |
|---|---|
| [14 import job tests](../tests/test_import_jobs.py) | Actual API and SQLite: acceptance, ownership, CSRF, cancellation before commit, rollback, retries, restart, changed input, quotas, shutdown and worker failure |
| [6 transaction failure tests](../tests/test_import_commit_failures.py) | Actual SQLite transactions with faults injected before/after commit; retained input and preserved success on lost acknowledgement; no claim of a real PostgreSQL disconnect |
| [13 late evidence tests](../tests/test_late_events.py) | Evidence enrichment, preserved analyst decisions/case/report, duplicate prevention, time/identity boundaries and rollback |
| [9 backup tests](../tests/test_pending_backup.py) | Actual SQLite snapshot/restore refusal and cleanup; old snapshot compatibility; PostgreSQL preflight checked with a simulated connection |
| [17 import transport tests](../frontend/src/importer.test.ts) | Browser transport simulated by Vitest: 202, polling, disconnection, timeout, ownership errors, cancellation and compatibility |
| [PostgreSQL smoke extension](../scripts/postgres_smoke.py) | CI exercises the real PostgreSQL backend for background duplicate import and cancellation after insertion; local exercise of this script used SQLite |
| [Browser workflow extension](../frontend/e2e/console.spec.ts) | Existing import workflows now await the saved job result; an additional API-mocked scenario checks monitor close/reopen, disconnection and cancellation |

Local runtime: Linux x86_64, Python 3.13.5. The unchanged RC2 checkout first passed 245 Python tests and six Vitest tests. This environment forbids Scapy's automatic network-interface discovery (`AF_NETLINK`). Local Python tests therefore disabled route autoload and temporarily replaced `NetworkInterfaceDict.reload` during pytest only. Parsers, PCAP decoding, rules, database operations and application workers still ran. No installed Scapy files or application networking code were changed for this workaround. Run the normal README command on an unrestricted supported host; GitHub CI uses that normal command.

Local browser execution was unavailable: downloading Playwright Chromium returned HTTP 403, and the system Chromium launcher pointed to a missing binary. No local E2E scenario ran, and no current screenshot or visual-accessibility result is claimed. The GitHub workflow is the browser and actual PostgreSQL validation gate for this iteration; its exact result is recorded with the PR/release. Docker, macOS, Windows, WSL2 and manual screen-reader testing were not performed in this Linux workspace.

The existing Starlette TestClient deprecation warning remains. Coverage does not trace the isolated EVTX/YARA subprocesses or the separate PostgreSQL drill. RC2 performance results and its 88/100 internal score are historical and were not remeasured or reassigned.

### Historical publication blocker

Publishing this development branch was blocked: the GitHub integration returned HTTP 403, `Resource not accessible by integration`, on creation of its Git tree. The command-line remote also had no GitHub write credential. Consequently no RC3 pull request, CI run, merge, tag or release was created. The prepared source and tests remain local pending a connection with repository write access. Do not treat the successful RC2 workflow runs as RC3 evidence. The five-job GitHub workflow must pass on the new branch before release approval.

## Historical RC2 verification · 12 December 2026

Apple Silicon arm64, macOS 27.2.1, Python 3.13.14, Node 24.22.3. Synthetic inputs only.

| Check | Evidence |
|---|---|
| Baseline rerun | [150 Python, 3 Vitest, lint and build](../benchmarks/rc1-baseline.txt), [6 browser tests](../benchmarks/ui-baseline.txt) |
| Backend and integration | [245 passed, 90% statement coverage](../benchmarks/backend.txt). Worker processes and the independent PostgreSQL drill run outside this tracer. One Starlette TestClient deprecation warning remains |
| Static checks | [Ruff](../benchmarks/lint.txt), [ESLint, TypeScript, 6 Vitest tests and production build](../benchmarks/ui-checks.txt) |
| Browser | [8 passed](../benchmarks/ui-e2e.txt) on Chromium and WebKit. Automated axe reported zero findings on the 14 checked desktop views in both. [Scope, seven widths and images](../benchmarks/ui-review.md) |
| Storage | SQLite migration, rollback and offline restore in [test_api.py](../tests/test_api.py). [PostgreSQL 17.12 recovery](../benchmarks/postgres-recovery.json) checks revision 003, 19 table projections, 11 evidence files, session invalidation, roles, sequence allocation and three refusals |
| Security regression | [Actor isolation, retry, stale selections, HTML escaping, manifest and rollback](../tests/test_professional.py), [parser limits and privacy](../tests/test_pro_analysis.py), [EVTX integrity](../tests/test_evtx.py) |
| Portfolio path | [Fresh demo](../benchmarks/portfolio-check.txt) with six new events, two alerts, six duplicates, evidence verification and matching report receipt |
| Performance | [Method and raw file format](PERFORMANCE-BENCHMARK.md). Final measurements and CI receipts accompany the [release](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.0.0-rc.2) |
| Dependency review | [Python](../benchmarks/pip-audit.txt) and [npm](../benchmarks/npm-audit.txt) reported no known advisories in the evaluated sets. [Scope](SECURITY-AUDIT.md) |

Follow the [README](../README.md), [drill](RESTORE-GUIDE.md) and [CI workflow](../.github/workflows/ci.yml) to reproduce the checks. Docker was unavailable on the Mac. Firefox runs separately on Linux CI. See the release for actual job conclusions. Browser coverage exercises representative paths and does not prove every possible button, role and state combination. No independent accessibility or security certification.

Historical files in benchmarks include clean-clone.txt, performance.json, postgres.txt and ui-firefox.txt. They are retained for RC1 comparison only. The release bundle check uses the tagged commit.

## After RC3 · separate development build

[RC3 PR](https://github.com/Vantyric/CYBER-SENTINEL/actions/runs/48984637589) and [main](https://github.com/Vantyric/CYBER-SENTINEL/actions/runs/48985006095) each passed all five jobs. RC3 still refers to merge 2917308.

The subsequent +followup.1 local suite has 322 Python tests, 34 Vitest tests, lint, build, the portfolio demo and 10 Chromium/WebKit scenarios. The fourth scenario checks the Arabic diagnostic and the unaltered English JSON response in a real failed attempt. The fifth still mocks API results. See [local checks](../benchmarks/follow-up/checks.txt), [browsers](../benchmarks/follow-up/browser.txt), [examples](AFTER-RC3.md) and [search measurements](PERFORMANCE-BENCHMARK.md). These results do not change the RC3 release counts.
