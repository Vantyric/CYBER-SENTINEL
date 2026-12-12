# Changes

## Unreleased · +followup.1

Adds import diagnostic localization, bounded EVTX variation, late arrival boundary checks, a rule coverage probe and a faster short-page path. [Practice guide](docs/AFTER-RC3.md).

## v1.0.0-rc.3 · 2026-12-12

Adds bounded background imports, progress recovery, cooperative cancellation and verified full-file replay after interruption. Preserves input when a transaction acknowledgement is uncertain. Late observations enrich existing alert/case evidence without replacing analyst decisions or report snapshots. Backups reject unfinished jobs whose input is not in the archive. Includes 54 new Python and 23 new frontend unit tests, a browser lifecycle scenario, and an extended PostgreSQL CI smoke check. [Behavior and limits](docs/RELIABLE-IMPORTS.md).

## v1.0.0-rc.2 · 2026-12-12

Professional Edition adds EVTX, recovery and retry, two correlation rules, richer analysis, guided investigations, PostgreSQL snapshots, custody verification and a revised interface. [Upgrade notes](RELEASE-NOTES.md).

## v1.0.0-rc.1 · 2026-12-12

Initial independent local SOC lab. Includes event parsing, correlation, casework, custody, PCAP and static file metadata, limited Sigma and YARA, local observables, six roles, guided training, bilingual interface, operator CLI and recorded tests. The candidate fixes SQLite backup finalization, PostgreSQL JSON aggregate bindings and Viewer report access. See [remaining limitations](docs/KNOWN-LIMITATIONS.md).
