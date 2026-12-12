# Local v1.0 acceptance ledger

Base reviewed · 3a4429911ea89e361ad48d1f220acf119f2da7a9. Initial states distinguish revalidation from new work. Each gate below needs execution evidence in the matching release receipt.

| Scope | Base | Acceptance | Evidence |
|---|---|---|---|
| Cases | Roles only | Old cases protected, grants and revocation govern links, totals, saved reports, exports and writes | PERMISSION-MATRIX.md, cross-account API tests |
| Custody | Unsigned hash receipt | External signer, independent trusted verifier, stale and tampered packets distinguished | SIGNING.md, test_signatures.py |
| Retention | No removal | Protected holds and case copies, fresh preview and restorable backup, manual admin only | RETENTION.md, test_retention.py |
| Imports | Existing worker | Retry/rollback, commit uncertainty, real disconnect, no unsafe snapshot | RELIABLE-IMPORTS.md, import tests and PG drill |
| Correlation | Existing enrichment | Cumulative links, frozen reports, visible limits, no universal order claim | DETECTION-ENGINE.md, late event tests |
| Readers | Partial profiles | Bounded generated inputs, clear rejected dialects | SUPPORTED-LOG-FORMATS.md, rule_capabilities |
| Console | Partial bilingual | Both languages/themes, keyboard, phone, axe, screen-reader scope | TEST-RESULTS.md, browser logs |
| Training | 10 cards + 2 guides | 30 distinct linked exercises with outcomes and limits | TRAINING-LAB.md and lab tests |
| Timing | Narrow search benchmark | Comparable on-disk workload with writer, cancellation and login timings | PERFORMANCE-BENCHMARK.md |
| Delivery | RC3 and follow-up | Locked clean install, upgrade/rollback, verified archives and remote gates | RESTORE-GUIDE.md, CI and signed-off release receipt |

See DEVELOPMENT-ROADMAP.md for work outside this local release. Historical RC2 scoring does not measure completion.
