# 1.1.0 · scope ledger

The [feature register](../FEATURE-MATRIX.csv) carries 240 earlier rows forward and adds U01–U17. 185 are full within their stated contract, 35 partial, 20 unsupported, five deferred, five unverified, four external and three experimental. A rejected unsupported dialect remains unsupported even when the rejection test passes. The 123 [requirements](../REQUIREMENTS-TRACEABILITY.csv), 106 [acceptance rows](../ACCEPTANCE-MATRIX.csv) and 41 [issue records](../BUG-REGISTER.csv) use different units. Do not add these counts.

Prior rows refer to the archived 1.0.1 audit by their original relative paths. New drivers and evidence are in the 1.1.0 audit. The [manifest](../EVIDENCE-MANIFEST.json) covers current committed material. The release receipt is authoritative for final CI and remote recovery. Only the local teaching scope is eligible for release. [Remaining work](KNOWN-LIMITATIONS.md) includes field calibration, support expansion, long workloads and storage controls.

---

# Local v1.0 acceptance ledger

Base reviewed · 3a4429911ea89e361ad48d1f220acf119f2da7a9. Local verification is summarized in [test results](TEST-RESULTS.md). The release receipt records the final remote and archive gates.

| Scope | Base | Result | Acceptance | Evidence |
|---|---|---|---|---|
| Cases | Roles only | Implemented and exercised | Old cases protected, grants and revocation govern links, totals, saved reports, exports and writes | PERMISSION-MATRIX.md, cross-account API tests |
| Custody | Unsigned hash receipt | Implemented and exercised | External signer, independent trusted verifier, stale and tampered packets distinguished | SIGNING.md, test_signatures.py |
| Retention | No removal | Implemented and exercised | Protected holds and case copies, fresh preview and restorable backup, manual admin only | RETENTION.md, test_retention.py |
| Imports | Existing worker | Revalidated and extended | Retry/rollback, commit uncertainty, real disconnect, no unsafe snapshot | RELIABLE-IMPORTS.md, import tests and PG drill |
| Correlation | Existing enrichment | Extended and tested | Cumulative links, frozen reports, visible limits, no universal order claim | DETECTION-ENGINE.md, late event tests |
| Readers | Partial profiles | Tested synthetic profiles | Bounded generated inputs, clear rejected dialects | SUPPORTED-LOG-FORMATS.md, rule_capabilities |
| Console | Partial bilingual | Automated checks passed, speech unconfirmed | Both languages/themes, keyboard, phone, axe, screen-reader scope | TEST-RESULTS.md, browser logs |
| Training | 10 cards + 2 guides | 30 linked exercises checked | 30 distinct linked exercises with outcomes and limits | TRAINING-LAB.md and lab tests |
| Timing | Narrow search benchmark | Measured before and after | Comparable on-disk workload with writer, cancellation and login timings | PERFORMANCE-BENCHMARK.md |
| Delivery | RC3 and follow-up | Upgrade and rollback checked, see receipt for archives and CI | Locked clean install, upgrade/rollback, verified archives and remote gates | RESTORE-GUIDE.md, CI and signed-off release receipt |

See DEVELOPMENT-ROADMAP.md for work outside this local release. Historical RC2 scoring does not measure completion.

## Maintenance 1.0.1

Five regression gates F01 through F05 supplement the stable workflow gates. See the [ledger](../ACCEPTANCE-MATRIX.csv), [test record](TEST-RESULTS.md) and [internal assessment](QUALITY.md). The patch does not change data ownership, schema, reader coverage or deployment scope.
