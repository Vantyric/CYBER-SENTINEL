## 1.1.0 · 13 December 2026 · private workspace and guided review

- Start a private workspace in Arabic or English, select storage and choose empty or synthetic. Restart without waiting for previous local connections to expire.
- Follow a skippable tour, read contextual help and use checkpoints for the thirty existing scenarios. Review first response and closure timing, aged cases, assets and rule totals.
- Read Wazuh and osquery JSON and selected PCAPNG files offline. Tune bounded correlation history. Exercise native file workers on Windows CI.
- Export pages with language selection, create hunt and review snapshots, sign out all sessions, configure separate manual retention ages and check signer revocation and freshness.
- Evaluate an optional local anomaly ranker against a fixed baseline. It increases false positives and requires human review.
- Follow [installation](docs/DEPLOYMENT-GUIDE.md), [illustrated guides](docs/USER-GUIDE.md), [tests](docs/TEST-RESULTS.md) and [limitations](docs/KNOWN-LIMITATIONS.md).

Schema 003 is unchanged. Back up both database and evidence before updating. Keep the original intact. Use [the recovery procedure](docs/RESTORE-GUIDE.md) for existing data. New wizard folders require a new path. The earlier release records follow.

---

# Cyber Sentinel v1.0.1 · local maintenance release

- Use the same address representation for event intake, exact IP searches and saved hunt promotion.
- Persist cleared optional fields in alerts, incidents, indicators, hunts and assets. Require an explicit confidence value on indicator edits.
- Improve light theme account contrast, narrow RTL export placement, Arabic task counts and mixed-direction timeline labels.
- Expand the bilingual portfolio with Arabic interviews, coding exercises, demonstrations and diagrams. Preserve database revision 003 and the locked third-party versions.

See [recovery](docs/RESTORE-GUIDE.md), [quality](docs/QUALITY.md) and [limits](docs/KNOWN-LIMITATIONS.md). Local trusted workspace only.

## Cyber Sentinel v1.0.0 · local learning and investigation

The release builds on 3a44299. See [case permissions](docs/PERMISSION-MATRIX.md), [evidence signatures](docs/SIGNING.md), [manual retention](docs/RETENTION.md), [training](docs/TRAINING-LAB.md) and the [Arabic Mac guide](docs/MAC.ar.md). The runtime keeps Alembic revision 003. Stop the old service, preserve a verified operational snapshot and restore beside the original. Managers must assign access to legacy cases. Older reports without a source ledger remain restricted to administrators. The ten-card lab upgrades explicitly.

Review [checks](docs/TEST-RESULTS.md) and [limits](docs/KNOWN-LIMITATIONS.md). The external release receipt supplies the final commit, tree, CI and archive verification. Keep original evidence, operational backups, signing keys and independent trust records outside the source archives.

## Previous candidate · v1.0.0-rc.3

This candidate adds saved background imports and improves evidence handling when logs arrive late. Accepted jobs can be followed after a page reload, cancelled cooperatively, or replayed from a verified private input after service restart. Processing stages are distinct from upload progress. Uncertain transaction acknowledgements preserve either the committed outcome or the input needed for recovery.

Existing alerts and linked cases gain newly supporting observations with a review history. Analyst decisions, case states and existing report snapshots remain intact. Repeated replay does not duplicate those additions. The rule engine's existing context limits remain.

**Upgrade:** stop the RC2 service, make and verify its offline backup, update the checkout, run `uv sync --frozen`, and rebuild the frontend with `npm ci` and `npm run build`. No new schema migration is required; revision 003 is retained. Existing synchronous import clients remain supported. From RC3 onward, finish or cancel all pending background imports before making an offline backup. Its backup format does not include queued raw inputs.

See [job behavior and limits](docs/RELIABLE-IMPORTS.md), [verification](docs/TEST-RESULTS.md), and [remaining scope](docs/KNOWN-LIMITATIONS.md). The RC2 internal score and performance measurements are historical, with no new score or throughput claim for this iteration. This remains a local educational release candidate.

## Historical Professional Edition · v1.0.0-rc.2

Import a generated binary Windows event log, follow processing, retry failed inputs and promote selected search results to a case. Twelve built-in signals, expanded local Sigma, YARA and STIX subsets, bounded offline TCP reconstruction and portable custody verification support the investigation. The bilingual console adds teaching guidance, guided exhibits and case tasks.

Start with the [README](README.md) and [seven-minute exercise](docs/portfolio/DEMO-WALKTHROUGH.md). Use a dedicated fresh training directory. Before upgrading an existing workspace, stop the service and retain a verified offline backup using its original version. Startup applies migration 003. Old cards are retained. Never mix a real workspace with demo data.

Review [test evidence](docs/TEST-RESULTS.md), [limitations](docs/KNOWN-LIMITATIONS.md) and [recovery instructions](docs/RESTORE-GUIDE.md). The GitHub release carries the commit-specific report and benchmark data. This is a local educational candidate. No hosted application, live sensor or forensic certification. MIT applies to original work. Dependencies have separate licenses.

## RC3 verification follow-up

The recovery transaction now precedes file cleanup. The client checks response identifiers and handles uncertain acceptance. Token progress distinguishes waiting and cancelled jobs. Backups reject malformed queue metadata. [Native validation](docs/TEST-RESULTS.md) includes an abrupt process exit and the PostgreSQL snapshot matrix. Read [the Arabic guide](docs/RC3-AR.md) before upgrading.
