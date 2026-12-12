# Roadmap after the candidate

RC3 adds [durable local import jobs and cumulative late evidence](RELIABLE-IMPORTS.md) after RC2. See [the validation record](TEST-RESULTS.md). The RC2 score is historical.

1. Extend Linux CI to native Apple Silicon Compose and manual screen-reader checks. Exercise longer PostgreSQL snapshots under storage pressure.
2. Extend the tested recovery matrix to prolonged disk pressure and database connection loss. The current implementation replays a complete saved input and retains a single writer. Add source-specific lateness budgets and an input-offset ledger only with proven recovery semantics. Establish equivalence on broader reordered multi-batch fixtures; cumulative evidence enrichment alone does not prove it.
3. Add independently signed custody checkpoints and per-case access policy before considering shared deployments. Model retention and legal holds before adding deletion.
4. Expand bilingual error messages, native EVTX fixtures, parser fuzz tests, consent-aware redaction and machine-readable rule compatibility reports.
5. Evaluate alert quality on separately labeled data with a false-positive budget before adopting any learned scoring.

## Follow-up priorities after v1.0.0-rc.3

| Priority | Decision and evidence |
|---|---|
| 1. Investigation clarity | Known import diagnostics are bilingual and completion is announced. Preserve original JSON. Broader service translations and manual screen-reader checks remain open |
| 2. Reader robustness | Two more generated single-chunk profiles and 24 deterministic bit mutations. Broader licensed provider templates and bounded fuzz campaigns still need a representative corpus |
| 3. Late evidence | Six submission orders and context cutoffs are executable. See [reanalysis policy](DETECTION-ENGINE.md). No universal order equivalence |
| 4. Search | Measured and removed redundant COUNT on provably short pages. Test concurrent snapshots and query plans before larger indexing changes |
| 5. Compatibility | [Executable examples](../scripts/rule_capabilities.py) exercise eight outcomes. Expand the examples with each supported operation. No conformance claim |
| 6. Writer scheduling | Measure queue waits, failure costs and disk pressure before adding offsets or parallel writers. Replaying a complete file currently keeps one atomic data transaction |
| 7. Custody | Establish separate key custody, rotation, revocation, a trusted time source and case-specific authorization tests across exports and derived views before broader sharing |
| 8. Retention | Proposed preview would show age, bytes, affected records and linked cases. Exclude pending imports, referenced evidence and holds. Require human review, verified backup and an audit receipt. No purge or automatic deletion is enabled |
| 9. Learning | [Two new practical exercises](AFTER-RC3.md) include expected records and model findings. They run outside the ten seeded cards |
| 10. Effectiveness | Gather independently labeled authorized observations and a separate evaluation sample before ML or precision, recall and F1 reporting |

Multi-tenant use, external connectors and PCAPNG require separate design, provenance and validation. They remain out of scope.
