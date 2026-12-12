# Cyber Sentinel reliability candidate · v1.0.0-rc.3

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
