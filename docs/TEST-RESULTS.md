# Verification record · 12 December 2026

Apple Silicon arm64, macOS 27.2.1, Python 3.13.14, Node 24.22.3. All application inputs were synthetic. Logs omit private path prefixes and randomly generated credentials.

| Check | Observed evidence |
|---|---|
| Backend and integration | [150 passed, 94% statement coverage](../benchmarks/backend.txt). The one-shot YARA worker runs in a separate interpreter outside the coverage tracer. A TestClient deprecation warning remains |
| Static checks | [Ruff](../benchmarks/lint.txt), [ESLint, TypeScript, 3 Vitest checks and production build](../benchmarks/ui-checks.txt) |
| Browser | [6 passed](../benchmarks/ui-e2e.txt) across Chromium and WebKit. Axe reported zero findings for the 14 checked desktop views on both. See [review and seven widths](../benchmarks/ui-review.md) |
| Firefox | [Profile initialization failure](../benchmarks/ui-firefox.txt) before app navigation. Excluded from pass totals |
| Storage | SQLite migration, duplicate writers, simulated outage, rollback, backup and clean restore in test_api.py. [PostgreSQL 17.12](../benchmarks/postgres.txt) in a temporary native cluster with JSONB, migrations, replay, evidence and summary checks |
| Portfolio path | [Fresh SQLite demo](../benchmarks/portfolio-check.txt) with six distinct events, two alerts, evidence verification and matching report receipt |
| Performance | [Four measured scales and methodology](PERFORMANCE-BENCHMARK.md) |
| Dependency review | [Python](../benchmarks/pip-audit.txt) and [npm](../benchmarks/npm-audit.txt) reported no known advisories in the evaluated sets. See [audit scope](SECURITY-AUDIT.md) |

Reproduce using the README commands, the [browser instructions](../benchmarks/ui-review.md) and [PostgreSQL smoke test](../scripts/postgres_smoke.py). Follow [the CI workflow](../.github/workflows/ci.yml) for exact Linux commands. Docker Compose was not exercised locally. Remote runs have independent status on GitHub.

## Linux CI

The [first remote run](https://github.com/Vantyric/CYBER-SENTINEL/actions/runs/48977335852) passed Python, console, PostgreSQL and secret checks. The subsequent compose-browser job builds the actual application image, initializes a disposable PostgreSQL lab, checks the local service and exercises Firefox. Its result applies to the Linux runner only. See the release receipt for the run attached to the final commit.
