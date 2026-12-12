# Roadmap after the candidate

RC3 adds [durable local import jobs and cumulative late evidence](RELIABLE-IMPORTS.md) after RC2. See [the validation record](TEST-RESULTS.md). The RC2 score is historical.

1. Extend Linux CI to native Apple Silicon Compose and manual screen-reader checks. Exercise longer PostgreSQL snapshots under storage pressure.
2. Extend the tested recovery matrix to prolonged disk pressure and database connection loss. The current implementation replays a complete saved input and retains a single writer. Add source-specific lateness budgets and an input-offset ledger only with proven recovery semantics. Establish equivalence on broader reordered multi-batch fixtures; cumulative evidence enrichment alone does not prove it.
3. Add independently signed custody checkpoints and per-case access policy before considering shared deployments. Model retention and legal holds before adding deletion.
4. Expand bilingual error messages, native EVTX fixtures, parser fuzz tests, consent-aware redaction and machine-readable rule compatibility reports.
5. Evaluate alert quality on separately labeled data with a false-positive budget before adopting any learned scoring.
