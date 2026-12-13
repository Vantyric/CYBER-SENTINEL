# Change and verify the lab

Start from [a clean install](DEPLOYMENT-GUIDE.md) and create a branch from main. Use synthetic inputs and a disposable workspace for development. Keep a browser profile separate from operational workspaces.

## Trace one change

1. Read the six-line [SSH fixture](../sample-data/log-ssh.txt) and the assertions in [portfolio_check](../scripts/portfolio_check.py). Start in [main](../backend/main.py) at ingest, then follow [jobs](../backend/jobs.py), [parsers](../backend/parsers.py), [pipeline](../backend/pipeline.py) and [engine](../backend/engine.py). The accepted transaction persists event, link and alert rows. Commit and cancellation behavior matter as much as a decoder.
2. Read [access](../backend/access.py) before adding a read surface. Apply visibility in SQL before count and pagination. Use the same policy for lists, detail, links, reports and downloads. Keep public projections in sync with field selection. Add an integration test with a removed membership and a fresh timestamp.
3. For another log profile, specify UTC conversion, omitted fields and duplicate identity. Add harmless input and malformed neighbors in tests. Mirror the selector in frontend/src/forms.tsx and localize errors. Document the profile. For example the osquery snapshot test checks row count without storing arbitrary query results.
4. For UI work start in [pages](../frontend/src/pages.ts), then main, views, forms, shared and records. Add help in learn and help. Use the existing translator and a direction-isolated identifier. Exercise keyboard dismissal, phone width, both languages and both themes. Build into frontend/dist and refresh the local application.
5. Keep migrations in migrations/versions and reconcile the generated [OpenAPI](openapi.json) with [domain behavior](API-DOCUMENTATION.md). Rehearse changes on a restored copy with the previous executable available for rollback. Rebuild package inventory after lock changes.

## Reproduce the main checks

```sh
uv lock --check
uv sync --frozen
uv run --frozen ruff check backend scripts tests migrations
uv run --frozen python -m pytest -q --cov=backend --cov-report=term-missing
uv run --frozen python -m scripts.portfolio_check
uv run --frozen python -m scripts.rule_capabilities
uv run --frozen python -m scripts.anomaly_lab evaluate
(cd frontend && npm ci && npm run lint && npm test && npm run build)
uv run --frozen python -m scripts.inventory
```

For browser checks use the **disposable Compose workflow** in [CI](../.github/workflows/ci.yml) as a reference. Tests that write require an isolated synthetic account, SENTINEL_TEST_URL, SENTINEL_TEST_ACCOUNT, SENTINEL_WRITE_LAB=1 and a generated SENTINEL_EVTX_SAMPLE. Install a Playwright browser and run the relevant project in frontend. Never point this at a personal environment. Unset test variables afterwards. A skipped test does not count as verification. For database checks see [recovery](RESTORE-GUIDE.md) and [performance](PERFORMANCE-BENCHMARK.md).

## Review

Document inputs, expected behavior, negative paths and measurable limits. Check the staged diff and licenses. Include a safe reproducer and evidence in the [PR template](../.github/pull_request_template.md). Follow [contribution guidance](../CONTRIBUTING.md), [conduct](../CODE_OF_CONDUCT.md) and [responsible reporting](../SECURITY.md). A green suite only describes its tested scope.
