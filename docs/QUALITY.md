# Internal candidate assessment

Local 1.0 uses the [acceptance ledger](CLOSURE.md), testing on the release tree and external CI receipts. The following score and deductions belong to RC2 only. They are historical and have no role in the current release decision.

The table below records RC2. The RC3 reliability work is described in [RELIABLE-IMPORTS.md](RELIABLE-IMPORTS.md) and [TEST-RESULTS.md](TEST-RESULTS.md). It has not been assigned a new numerical score. A test count or coverage percentage is not a percentage of project completion; the remaining release gates still apply.

The baseline scored 77/100. This rubric evaluates a local learning project, with scores assigned by the implementers. It cannot establish detection accuracy, employment experience, admissibility or production readiness.

| Area | RC1 | RC2 | Evidence and remaining deduction |
|---|---:|---:|---|
| Functions | 16 | 19/20 | [Import recovery, guided exhibits and hunt promotion](../tests/test_professional.py). No background resume or managed retention |
| Design | 12 | 14/15 | [Three passes and axe](../benchmarks/ui-review.md). Some English remains and screen readers need manual review |
| Security | 10 | 12/15 | [Role, receipt and restore checks](../benchmarks/postgres-recovery.json). One trust domain, unsigned anchors and native reader exposure |
| Architecture | 8 | 9/10 | [Schema and two database paths](DATA-MODEL.md). Writes still serialize |
| Detection | 7 | 8/10 | [Twelve signals and tested dialects](DETECTION-ENGINE.md). Bounded context, synthetic fixtures, no field calibration |
| Tests | 8 | 9/10 | [Regression and integration evidence](TEST-RESULTS.md). Native Mac Docker and Windows remain untested |
| Performance | 7 | 8/10 | [Reproducible multi-engine workload](PERFORMANCE-BENCHMARK.md). Single session and narrow mix, substring scans scale with data |
| Documentation | 9 | 9/10 | [Practical demonstration](portfolio/DEMO-WALKTHROUGH.md). Domain payload details still require reading source |
| **Total** | **77** | **88/100** | **Release candidate** |

The score assumes completion of the published measurement matrix. Check the release report against the raw data. The 90-point target remains open. [Remaining scope](KNOWN-LIMITATIONS.md) and [gates](../ACCEPTANCE-MATRIX.csv) are tracked separately.
