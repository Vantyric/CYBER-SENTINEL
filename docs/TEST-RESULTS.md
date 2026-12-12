# Verification record · 12 December 2026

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
