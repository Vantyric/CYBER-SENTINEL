# A first investigation with CYBER SENTINEL

[العربية](USER-GUIDE.ar.md) · [Install](DEPLOYMENT-GUIDE.md) · [Recovery](RESTORE-GUIDE.md) · [Developer guide](DEVELOPER-GUIDE.md)

Use the launcher in the checkout. Pick a new folder outside the code, en or ar, SQLite, a local administrator name, your own long passphrase twice and option 2. Open the printed loopback URL on this computer. Sign in and look for Synthetic lab. Your first objective is to explain why six observations produce two alerts, one case and one verifiable copy. Follow sections 2, 3, 4, 8 and 12 in that order.

## Finding your way

Open the sidebar using the menu on small displays. Collapse it for more table space. Use Ctrl or Command + K for workspace search. Tab moves focus, Enter activates a selected control and Escape closes a dialog. The question mark opens bilingual Help and Replay tour. The book toggles short lessons. Change language or theme at the top. Refresh reloads the current view. Sign out beside your name.

Search terms combine. Use up to twelve terms in 400 characters, such as host:auth-01 event_type:login_failed, or use Filters for exact fields. Since includes its UTC instant, Until excludes it. Use a timestamp with an offset such as 2026-12-11T09:00:00Z. Change newest/oldest order, remove a chip or clear all filters. Page through results and open a row to see its references. Missing buttons can reflect your role or case membership. A blank page after an edit may need a refresh.

Export uses the first filtered matches, at most 200, five network analyses or ten reports. CSV is for tabular review, JSON for structured data, Markdown for notes and HTML for reading or Print → Save as PDF. Review text and identifiers before sharing. Larger exports use [API pages](API-DOCUMENTATION.md).

## 1 · Overview

**Read the time window**

Select any point on the chart to inspect that interval. Event counts use occurrence time. Alerts use creation time. Active cases reflect your access. Registered assets are shared.

Read the four headline counts, then use Last 6 hours, 24 hours, 7 days or 30 days. Switch Events/Alerts and select an interval to open its exact start and end filters. Compare active cases with the 24-hour age flag. Follow a rule ID or a source. The mean time to first update or closure counts only recorded, eligible transitions. A dash means no samples. Analyze activity opens descriptive statistics. For the separate learned model see the [anomaly lab](AI-ENGINE.md).

![Overview](../screenshots/guide/en-overview.png)

## 2 · Events

**From input to observation**

The parser maps each record to UTC fields and a fingerprint. Try host:auth-01 and compare occurrence time with ingestion time. Review rejected rows before relying on totals.

Choose Import logs. Select SSH and sample-data/log-ssh.txt. Keep Import history open until the transaction completes. Check accepted, rejected, duplicate and alert counts. Close the window without cancelling, or request cancellation and verify the final state. Retry with identical bytes when allowed. Try Wazuh and osquery with their two JSONL samples. A file is limited to 10 MiB and 20,000 records. See [format contracts](SUPPORTED-LOG-FORMATS.md).

![Events](../screenshots/guide/en-events.png)

## 3 · Alerts

**Review the detection**

Follow the rule and event IDs. Compare the host, account and time window. A match needs context before escalation. Record a reason for a priority change.

Search host:lab-gateway without a date restriction. Open CS-001 and CS-002, compare the event IDs and review the reason. Edit owner, note and severity with a reason. Choose Acknowledged, Investigating, Escalated, Resolved or False Positive. Batch update accepts IDs and one state. Linking requires a writable case. A changed alert may have more observations than an earlier report.

![Alerts](../screenshots/guide/en-alerts.png)

## 4 · Incidents

**Reconstruct a case**

Link alerts to a single case to deduplicate shared evidence. Inspect the timeline and record a decision separately from what the data shows. No endpoint action is taken.

Create a titled incident using the two alert IDs. Inspect the six unique events. Add tasks, mark them complete, and enter the decision, actions and lessons. Move through triage, investigation, containment planning, remediation planning, recovery and closure. Filter the timeline to check order. A manager assigns readers and editors using exact enabled account names. Reopen details to verify grants. Planning causes no external action.

![Incidents](../screenshots/guide/en-incidents.png)

## 5 · Threat hunting

**Test a hypothesis**

Run a saved search and inspect its filters. Check whether the time window could exclude evidence. Promote only reviewed matching event IDs to a case.

Use Save hunt from Events to preserve title, query, host, source, event type, severity, hours or bounds, notes and outcome. Run the saved hunt and use Promote to case with reviewed IDs. Re-run after time filters change. The server checks that each selected event still matches. Compare two runs by exporting each result with its UTC window. There is no scheduler.

![Threat hunting](../screenshots/guide/en-hunts.png)

## 6 · Network analysis

**Reconstruct traffic**

Select an endpoint in the graph to isolate its flows. TCP gaps mean bytes were missing from the capture. Compare sequence overlaps before trusting reconstructed metadata.

Open exercise.pcap or import an authorized PCAP / PCAPNG. Compare endpoints, six packets and four flows in the built-in sample. Select a node, inspect the stream intervals and check missing ranges. The preview can be shorter than the capture. Unsupported blocks or link types may reject the file. No decryption. Read [capture limits](NETWORK-ANALYSIS.md).

![Network analysis](../screenshots/guide/en-network.png)

## 7 · Threat intelligence

**Test an observable**

Check source, confidence and expiry before activating an indicator. Review exact matches and run the detection rules again. The application never visits indicator URLs.

Create a domain such as training.example with source Synthetic, confidence, severity, tags, expiry and notes. Start inactive. Inspect exact matches, then activate only after review. CSV / JSON / STIX opens the file importer. Duplicate values or unsupported objects can reject the whole batch. STIX exports observables only. No link is visited. See [intelligence](THREAT-INTELLIGENCE.md).

![Threat intelligence](../screenshots/guide/en-indicators.png)

## 8 · Digital forensics

**Check the chain**

Verify the file and compare its SHA-256 with an independently held receipt. Export the custody manifest. Anyone controlling the database could rewrite an unsigned chain.

Import the same six-line file using the incident ID and a descriptive source. Verify the copy. Compare SHA-256 and SHA-512 with the original, then review the custody entries. Transfer changes the custodian label. Download the receipt after verification or transfer. The latest digest changes. For signed packets use an independently trusted public key and a separate checkpoint, following [signing](SIGNING.md).

![Digital forensics](../screenshots/guide/en-evidence.png)

## 9 · File analysis

**Interpret a static match**

Review file headers, entropy and YARA matches together. High entropy can be normal in compressed files. The scanner never runs the uploaded sample.

Select the harmless marker.txt exercise. Check the type, byte count, hashes, entropy and LabMarker result. To reproduce, import a small local text file containing SENTINEL_TEST. No sample is executed. The 8 MiB limit, header-only identification and restricted literals limit interpretation. Treat a match as a review item. Keep your original separately.

![File analysis](../screenshots/guide/en-files.png)

## 10 · Detection rules

**Explain the rule**

Preview a Sigma selection on synthetic events or a YARA literal on harmless text. Check the supported syntax, source and license. Compare expected matches with actual results.

Inspect rule CS-001 and its time window. An administrator can import the definition in sample-data/log-sigma.yml with kind, source and license, preview on synthetic data and enable or disable a rule. Run rules replays a bounded recent set. Check truncation before interpreting zero matches. A technique label is an educational link. See [rule examples](DETECTION-ENGINE.md).

![Detection rules](../screenshots/guide/en-rules.png)

## 11 · Assets

**Check source freshness**

Compare each asset’s registered sources with its latest recorded event. A delay may mean ingestion is late. Registration alone gives no proof of live connectivity.

Create a host named lab-gateway with its OS, address, environment, owner, type, criticality and expected sources. Use the exact log spelling. Review last observed data and related activity. An expected host can be evaluated for silence when a prior observation exists. Missing or late logs can reflect a delayed export.

![Assets](../screenshots/guide/en-assets.png)

## 12 · Reports

**Review before sharing**

A report captures a point in time. Check its scope, target ID and evidence references. Verify evidence again when needed and read free text for private details before export.

Choose Create, title, resource and optional ID. Select incidents and the case number for the SSH walkthrough. Other choices include overview, events, alerts, indicators, captures, files, evidence, rules, saved hunts and reviews. Overview has no ID. A summary uses up to 50 rows or five captures. Compare the newer-evidence notice, then create a new snapshot. Use the detail export for a single report.

![Reports](../screenshots/guide/en-reports.png)

## 13 · Training lab

**Practice an investigation**

Select a scenario, write down what you expect to find, and follow the linked records. Compare your reasoning with the reference answer only after reviewing the evidence.

Load synthetic data only in a new empty workspace. Filter Beginner, Intermediate or Advanced. Begin with lesson 1. Read the objective, follow the linked evidence, try the questions, reveal the solution and compare your report to its rubric. Check off completed practice locally. Browser storage on the same origin can be shared or cleared. It records lesson numbers only. See [30 checkpoints](TRAINING-CHECKPOINTS.md).

![Training lab](../screenshots/guide/en-lab.png)

## 14 · Settings

**Review access and changes**

Roles are checked on the server. Check import attempts for rejected records and the audit trail for changes. Configuration reviews use reported settings only.

Check database and time zone. Change password signs you out. Sign out everywhere revokes all your sessions. Review a synthetic host's reported firewall, updates, privileged access, MFA, write rights and services. These are declarations. Administrators manage Accounts, Audit trail, Imports and Retention. Preview, place holds and verify a backup before any approved removal. See [roles](PERMISSION-MATRIX.md) and [retention](RETENTION.md).

![Settings](../screenshots/guide/en-settings.png)

[Resolve installation and workflow errors](TROUBLESHOOTING.md)
