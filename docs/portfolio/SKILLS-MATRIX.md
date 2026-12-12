# Skills matrix

This table maps implementation evidence to practical exercises. It records what can be inspected in the project. Personal proficiency depends on being able to reproduce, explain and extend the behavior.

| Area | Implementation | Evidence to inspect | Demonstrate understanding |
| --- | --- | --- | --- |
| Python data normalization | [parsers.parse and _record](../../backend/parsers.py) | [Format and rejection tests](../../tests/test_parsers.py) | Add a field alias with a precedence test. |
| Detection engineering | [engine.detect and sigma](../../backend/engine.py) | [Threshold and malformed rule tests](../../tests/test_engine.py) | Explain the effect of a one-second boundary change. |
| Threat intelligence | [operations.indicator](../../backend/operations.py) and [engine._index](../../backend/engine.py) | [Indicator tests](../../tests/test_engine.py) | Compare an expiry at evaluation time with an active indicator. |
| Relational modeling | [Event, Alert, Link, CaseEvent](../../backend/db.py) | [Six-event replay](../../benchmarks/portfolio-check.txt) | Draw both alert-to-event and incident-to-event joins. |
| API design | [FastAPI handlers](../../backend/main.py) | [API integration suite](../../tests/test_api.py) | Follow a malformed upload and explain its response. |
| Access control | [auth.current and authorize](../../backend/auth.py) | [Role tests](../../tests/test_api.py) | Compare a permitted role with a denied role on one write. |
| Case management | [operations.link, change and report](../../backend/operations.py) | [Interview exercise](../../scripts/portfolio_check.py) | Find three shared event IDs and explain the union. |
| Evidence integrity | [operations.custody and verify](../../backend/operations.py) | [Chain and snapshot tests](../../tests/test_api.py) | Explain what a storage administrator could rewrite. |
| Network forensics | [analysis.pcap](../../backend/analysis.py) | [Capture parsing and privacy tests](../../tests/test_analysis.py) | Reconcile captured bytes with the rate and duration. |
| Static inspection | [analysis.static](../../backend/analysis.py) and [worker](../../backend/yara_worker.py) | [Rule restriction tests](../../tests/test_analysis.py) | Explain a positive literal match and one false inference to avoid. |
| Search and reporting | [search, clean and render](../../backend/search.py) | [Import and export tests](../../tests/test_api.py) | Contrast the time filters and inspect residual private fields. |
| React and TypeScript | [Console components](../../frontend/src/views.tsx) and [helpers](../../frontend/src/lib.ts) | [Vitest cases](../../frontend/src/lib.test.ts) | Preserve an Arabic search value containing an ampersand. |
| Accessibility and localization | [Application shell](../../frontend/src/main.tsx) | [Playwright and axe cases](../../frontend/e2e/console.spec.ts) | Open a command dialog by keyboard and check focus in RTL. |
| Measurement | [Benchmark implementation](../../scripts/benchmark.py) | [Raw latency samples](../../benchmarks/performance.json) | Compute a nearest-rank percentile and state the workload. |
| Recovery and delivery | [SQLite snapshot](../../backend/backup.py) and [CI definition](../../.github/workflows/ci.yml) | [Restore exercise](../../tests/test_api.py), [test results](../TEST-RESULTS.md) | Separate a source checkout from a private runtime backup. |

A linked test file describes an available check. Consult the execution record for actual outcomes, operating systems and remaining gaps.
