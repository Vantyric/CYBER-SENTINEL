# From a normalized event to an alert

`backend/engine.py` contains pure detection logic. `backend/pipeline.py` loads the replay window and stores findings and their supporting event IDs in the same transaction as ingestion. Signals are triage hypotheses. Confirm or dismiss them using authorized evidence and change records.

## Built-in rules

| ID | Severity | Predicate | A possible explanation to check |
|---|---|---|---|
| CS-001 | High | Five failed sign-ins within 300 seconds inclusive | Stale service credentials |
| CS-002 | Critical | A successful sign-in after three failures strictly earlier within 600 seconds inclusive | User recovered access |
| CS-003 | Medium | Explicit `unusual_auth` with a `synthetic` tag | A lab label, with no behavioral model behind it |
| CS-004 | High | `account_change` | Scheduled provisioning |
| CS-005 | Medium | An expected host's latest event is older than 3,600 seconds at evaluation | Batch delay or a maintenance window |
| CS-006 | High | Local, active IOC matches and has no expiry or expires after evaluation | A shared service or outdated intelligence |
| CS-007 | Medium | `network`, at least 1,000,000 outbound bytes and destination port ≥ 49152 | Scheduled data transfer |
| CS-008 | Low | SHA-256 of the ASCII bytes `CYBER SENTINEL TEST` without newline | Harmless test string |
| CS-009 | High | Suricata `alert` at high or critical severity | Sensor false positive |
| CS-010 | Medium | `security_change` | Approved policy deployment |

The authentication key combines host, source IP and username. All three are required. Events are ordered by UTC occurrence time and then local row ID. Each sign-in success clears that group's failure history. CS-001 reports the five triggering failures and suppresses another signal for the group through the next 300 seconds. CS-002 reports the three most recent qualifying failures plus the success. A tie with the success cannot prove temporal precedence.

CS-005 only considers expected hosts with observed history through the evaluation time. No signal means nothing about live connectivity. No background timer is implied. CS-006 indexes canonical IP addresses, case-folded domains without a final period, case-folded hashes, and HTTP(S) URLs with lowercased authority but exact path. It compares both endpoint addresses and the corresponding explicit event fields. Multiple fields matching one event share a finding. The engine performs no lookups, DNS requests or URL visits. Omit credentials, fragments and query strings from URL indicators.

## Replay boundaries

During batch correlation the database selects the current import plus up to 5,000 most recently inserted authentication events. A replay without a batch uses at most the latest 25,000 inserted records. The latest non-future record for each of up to 200 expected hosts supplements either selection. Large windows can miss older context, especially for late data. A snapshot sorts by event time before detection. Duplicate fingerprints within the snapshot are skipped. Alert identity is a hash of rule ID, version and triggering event fingerprint, with local row ID as a fallback. A changed trigger can produce a new alert. A later replay does not silently overwrite prior analyst history. Check the linked events before merging findings. The ingestion pipeline caps the event × rule product at 1,500,000 and rejects runs with over 10,000 matches.

## Educational ATT&CK mapping

The labels below were reviewed against [MITRE ATT&CK® Enterprise v20.1, released 13 October 2026](https://attack.mitre.org/resources/versions/). The displayed tactic is one context per mapping. The application includes original associations and short identifiers, with no imported ATT&CK dataset. A mapped rule count measures annotations only.

| Rule | Technique | Tactic | Basis and limitation |
|---|---|---|---|
| CS-001 | [T1110 Brute Force](https://attack.mitre.org/techniques/T1110/) | Credential Access | Repeated failures could reflect guessing. A threshold cannot establish intent. |
| CS-002, CS-003 | [T1078 Valid Accounts](https://attack.mitre.org/techniques/T1078/) | Initial Access | Review suspicious successful access or an explicitly labeled lab example. Neither verifies account misuse. |
| CS-004 | [T1098 Account Manipulation](https://attack.mitre.org/techniques/T1098/) | Persistence | Account modifications merit checking for persistent access. Routine changes also match. |

## Local Sigma subset

See the [Sigma 2.1.0 specification](https://sigmahq.io/sigma-specification/specification/sigma-rules-specification.html) and [modifier reference](https://sigmahq.io/sigma-specification/specification/sigma-appendix-modifiers.html). This application implements a restricted dialect. Start with [the sample rule](../sample-data/log-sigma.yml) and [six synthetic SSH records](../sample-data/log-ssh.txt). Expect five matches for the custom rule, one CS-001 and one CS-002. The preview endpoint tests the bundled 24-hour lab separately, where 40 failures match this sample. A single-rule probe cannot measure recall.

* Require a title, a logsource map and a detection map with 1–12 named selection maps plus a condition. Use `logsource: {}` for all events. Our exact case-insensitive bindings are product → source_type, category → event_type and service → process_name. Every supplied binding must match.
* Within a selection, all field tests must match. Lists of up to 16 literal values use OR. String operations support equality, `contains`, `startswith` and `endswith` after Unicode case folding. Numeric `gt`, `gte`, `lt` and `lte` apply to ports and bytes_out. Missing fields fail that test. Combine selection names with parentheses, `not`, `and` and `or` in descending precedence.
* Supported fields are host, source_type, event_type, severity, event_code, message, source_ip, destination_ip, username, process_name, file_hash, domain, url, source_port, destination_port and bytes_out. See `_ALIASES` for Windows-style aliases. Regexes, wildcards, chained modifiers, aggregation, keyword selections, placeholders, general Sigma correlations and external taxonomy translation are unsupported.
* Only UTF-8 YAML up to 16 KiB is accepted. A token preflight rejects anchors, aliases, tags and directives. A string-only loader rejects duplicate keys. The condition parser emits a bounded postfix expression, interpreted without code execution. Imported rule IDs derive from the YAML bytes. A new document is a separate rule. Source defaults to author or local import. License defaults to unspecified. Review rights before sharing any rule.

Run `uv run pytest tests/test_engine.py tests/test_parsers.py` to exercise positive, negative, boundary, reordering, replay and unsafe-input cases.
