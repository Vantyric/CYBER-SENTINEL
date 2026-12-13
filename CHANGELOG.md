## 1.1.0 · 13 December 2026 · private workspace and guided review

- Start a private workspace in Arabic or English, select storage and choose empty or synthetic. Restart without waiting for previous local connections to expire.
- Follow a skippable tour, read contextual help and use checkpoints for the thirty existing scenarios. Review first response and closure timing, aged cases, assets and rule totals.
- Read Wazuh and osquery JSON and selected PCAPNG files offline. Tune bounded correlation history. Exercise native file workers on Windows CI.
- Export pages with language selection, create hunt and review snapshots, sign out all sessions, configure separate manual retention ages and check signer revocation and freshness.
- Evaluate an optional local anomaly ranker against a fixed baseline. It increases false positives and requires human review.
- Follow [installation](docs/DEPLOYMENT-GUIDE.md), [illustrated guides](docs/USER-GUIDE.md), [tests](docs/TEST-RESULTS.md) and [limitations](docs/KNOWN-LIMITATIONS.md).

Schema 003 is unchanged. Back up both database and evidence before updating. Keep the original intact. Use [the recovery procedure](docs/RESTORE-GUIDE.md) for existing data. New wizard folders require a new path. The earlier release records follow.

---

# Changes

## v1.0.1 · 2026-12-13

- Use the same address representation for event intake, exact IP searches and saved hunt promotion.
- Persist cleared optional fields in alerts, incidents, indicators, hunts and assets. Require an explicit confidence value on indicator edits.
- Improve light theme account contrast, narrow RTL export placement, Arabic task counts and mixed-direction timeline labels.
- Expand the bilingual portfolio with Arabic interviews, coding exercises, demonstrations and diagrams. Preserve database revision 003 and the locked third-party versions.

## v1.0.0 · 2026-12-12

- Case membership and source-aware snapshots. Manual protected retention with holds, paired recovery snapshots and audit receipts.
- Independent encrypted-key signing and verification for custody receipts. Safer cleanup after lost evidence commit replies.
- Thirty bilingual exercises, visible context limits and stale-report notices. Broader generated input and dialect validation.
- Side-by-side Mac upgrade and tested PostgreSQL disconnection, queue storage errors and process interruption. Schema remains 003. See [limits](docs/KNOWN-LIMITATIONS.md).

## Historical main build · +followup.1

Adds import diagnostic localization, bounded EVTX variation, late arrival boundary checks, a rule coverage probe and a faster short-page path. [Practice guide](docs/AFTER-RC3.md).

## v1.0.0-rc.3 · 2026-12-12

Adds bounded background imports, progress recovery, cooperative cancellation and verified full-file replay after interruption. Preserves input when a transaction acknowledgement is uncertain. Late observations enrich existing alert/case evidence without replacing analyst decisions or report snapshots. Backups reject unfinished jobs whose input is not in the archive. Includes 54 new Python and 23 new frontend unit tests, a browser lifecycle scenario, and an extended PostgreSQL CI smoke check. [Behavior and limits](docs/RELIABLE-IMPORTS.md).

## v1.0.0-rc.2 · 2026-12-12

Professional Edition adds EVTX, recovery and retry, two correlation rules, richer analysis, guided investigations, PostgreSQL snapshots, custody verification and a revised interface. [Upgrade notes](RELEASE-NOTES.md).

## v1.0.0-rc.1 · 2026-12-12

Initial independent local SOC lab. Includes event parsing, correlation, casework, custody, PCAP and static file metadata, limited Sigma and YARA, local observables, six roles, guided training, bilingual interface, operator CLI and recorded tests. The candidate fixes SQLite backup finalization, PostgreSQL JSON aggregate bindings and Viewer report access. See [remaining limitations](docs/KNOWN-LIMITATIONS.md).
