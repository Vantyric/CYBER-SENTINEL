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
| CS-011 | Medium | Three distinct accounts with failures from one client to one host in 120 seconds inclusive | Shared terminal or gateway |
| CS-012 | High | An account change within 900 seconds after a strictly earlier successful sign-in for the same host and username | Approved account maintenance |

The authentication key combines host, source IP and username. All three are required. Events are ordered by UTC occurrence time and then local row ID. Each sign-in success clears that group's failure history. CS-001 reports the five triggering failures and suppresses another signal for the group through the next 300 seconds. CS-002 reports the three most recent qualifying failures plus the success. A tie with the success cannot prove temporal precedence.

CS-005 considers the first 200 expected hosts by asset ID. Each needs an observation at or before evaluation time. Equal timestamps use the highest local event ID. Hosts outside this selection are excluded from the silence rule because their partial histories could suggest a false outage. A signal cannot establish live connectivity. The rule runs during correlation without a background timer.

CS-006 indexes canonical IP addresses including IPv4-mapped IPv6, case-folded domains without a final period, case-folded hashes, and HTTP(S) URLs with lowercased authority but exact path. It compares both endpoint addresses and the corresponding explicit event fields. Multiple fields matching one event share a finding. The engine performs no lookups, DNS requests or URL visits. Omit credentials, fragments and query strings from URL indicators.

CS-011 tracks the latest failure for each account. After a match it suppresses further findings for that host and client for 120 seconds inclusive. A repeat from one account updates its time without adding another account. The finding cites the three most recent distinct accounts. An unknown host, missing client address or empty username cannot qualify.

CS-012 keeps the newest successful sign-in at each of the last two distinct times for a host and account, so an exact tie cannot hide a qualifying earlier record. It links a change to the closest qualifying sign-in. A username might describe a change target or a signed-in user, depending on the source. Analysts must inspect the original event context before attributing responsibility.

New alerts store the rule version and occurrence bounds of the supporting records. Earlier alerts from RC1 keep their original history. Startup adds missing built-in rule IDs and preserves operator activation choices.

## Replay boundaries

Operators can expand batch history to 20,000 and manual replay to 50,000. See [configuration, resource costs and boundary tests](CORRELATION-ENGINE.md). The experiments below use the defaults unless otherwise stated.

With the [default replay settings](CORRELATION-ENGINE.md), batch correlation selects the current import plus up to 5,000 most recently inserted login failures, login successes and account changes outside that import. History is queried only when one of those types occurs. The interval runs from the earliest to the latest such timestamp padded by 15 minutes on both sides. With at most 100 distinct identity hosts the query also restricts history to those hosts. A replay without a batch defaults to the latest 25,000 inserted records. The latest non-future record for each of up to 200 expected hosts supplements either selection. Large windows can miss older context, especially for late data. A snapshot sorts by event time before detection. Duplicate fingerprints within the snapshot are skipped. Alert identity is a hash of rule ID, version and triggering event fingerprint, with local row ID as a fallback. A changed trigger can produce a new alert. A later replay does not silently overwrite prior analyst history. Check the linked events before merging findings. The ingestion pipeline caps the event × rule product at 1,500,000 and rejects runs with over 10,000 matches.

### Reading the replay result

The import result, attempt history and `POST /api/v1/rescan` response include a `replay` object when correlation ran. A duplicate-only import skips correlation. Earlier builds lack this field. Newly created alerts record the selection that produced them. Alerts receiving additional support record the selection at the last enrichment. An unchanged rescan leaves their saved context intact.

| Field | Interpretation |
|---|---|
| `mode`, `limit` | Effective configured limit. Defaults are 5,000 eligible history rows for `batch` and 25,000 stored events for `rescan`. |
| `selected` | Rows taken from that selection. The incoming batch and expected-host supplement are excluded from this counter. |
| `truncated` | A further eligible row existed beyond the limit. A full selection with no extra row returns false. |
| `expected_hosts_truncated` | More than 200 assets were expected. Only the first 200 have a latest-event lookup and can participate in CS-005. |

Both flags can be false even when relevant evidence was never imported, had an excluded type, or lay outside the selected interval. The limits apply before supplementary expected-host observations. If a limit was reached, preserve the original workspace and follow the comparison procedure below.

بالعربية، يعرض سجل الاستيراد نطاق الكشف. يظهر تحذير عند استبعاد سجلات مؤهلة بسبب حدّ الاستيراد أو إعادة الفحص، أو تجاوز 200 مصدر متوقع. راجع وقت الحدث وترتيب إدخاله. غياب التنبيه وحده لا ينفي وقوع النشاط.

### Cumulative support after late observations

RC3 adds evidence enrichment for an existing alert identity. A replay that finds previously unlinked supporting events appends their IDs and relational links instead of discarding that additional support. It retains earlier evidence, status, owner, severity, notes, creation time and analyst history. The system history entry records previous, added and currently matching event IDs, together with the occurrence bounds for that replay. Repeating the same evidence does not add another enrichment entry.

An enriched alert declares `evidence_policy: cumulative`. Its combined `event_ids` and occurrence bounds cover support retained across evaluations; they do not claim that every old record belongs to the latest matching window. For CS-012, a late-arriving nearer login can therefore be added while the earlier login remains in the review record. A linked case gains the new event references and explicit timeline entries without changing its decision or reopening it. Existing report snapshots do not change; generate a new report after reviewing the updated case.

Enrichment operates within the selection limits above. It does not automatically retract earlier alerts, guarantee detection of all late context or establish equivalence for arbitrary multi-batch ordering. The ingestion result's `alerts` field counts newly created alerts only. See [the operational contract](RELIABLE-IMPORTS.md#late-observations-and-cumulative-alert-evidence) and [the regression cases](../tests/test_late_events.py).

In this release the most recent enrichment exposes `matched_event_ids`, `matched_first_observed` and `matched_last_observed` on the alert itself. Its history entry also records `matched_reason` and the selection limits. For example, a nearer fourth failure can replace the earliest of three failures supporting CS-002. The three used in that evaluation and the success are listed in `matched_event_ids`. All five IDs remain in `event_ids`. A failure at exactly the success time provides no additional support.

Opening an authorized report via `GET /api/v1/reports/{id}` computes `newer_evidence` separately from the saved snapshot. A true value invites a fresh report after review. The comparison covers new event links on included alerts and cases, new case alert links, new case evidence timeline entries, and custody additions on included evidence. A single-case report can also compare the saved custody heads when present. Collection checks cover only the records actually captured. A note or status change alone does not raise this flag. Other report types lack this comparison. The flag conveys no independent guarantee of freshness or integrity. The frozen report, references and exports stay unchanged. See [case permissions](PERMISSION-MATRIX.md) and [report regression tests](../tests/test_replay_scope.py).

### When to run the rules again

If authorized records arrive late or an applicable rule was disabled, capture the current alert IDs, supporting events and case decision first. Compare occurrence time with ingestion order and verify the host and account keys. A duplicate-only import skips correlation. An analyst with alert write access can choose **Detection rules → Run rules** or send an authenticated `POST /api/v1/rescan` to evaluate the recent workspace with the currently enabled rules and indicators. This action can create alerts and append evidence to existing cases. Record the run and review the affected histories even if the response reports zero new alerts.

The following observations are reproducible with `uv run --frozen python -m pytest -q tests/test_late_events.py` in disposable SQLite workspaces without expected-host supplements.

| Experiment | Observed interpretation |
|---|---|
| Submit successful sign-ins at −900 and −1 seconds and one account change at time zero in six possible orders, one row per batch | All six orders produce one CS-012 alert for the change. When the nearer sign-in arrives last, the first match has already used the earlier sign-in. Both are retained. In the other four orders only the nearer sign-in supports the change. |
| Submit the change first and the matching sign-in last at the inclusive −900 second boundary | With 4,999 newer eligible history rows the change fits. At 5,000 it drops out. In this one-host test, rows of another type, on another host or outside the padded interval do not consume that quota. The manual rescan recovers the missed match while both records remain in its larger selection. |
| Re-enable CS-012 with two sign-ins followed by 24,997 unrelated rows and two corresponding changes | The manual scan includes the second sign-in at position 25,000 from the newest insertion. The first at position 25,001 drops out. Even unrelated records with older occurrence times consume this quota when inserted later. |

If a required record has fallen outside the selection, document the gap. Preserve the original workspace and review authorized source copies in a fresh isolated workspace with a bounded, time-ordered subset covering the relevant rule window. Record the source digests, rule versions, time range, missing records and differences in configuration. Compare event content and source references across workspaces because local row IDs can change. A missing alert alone cannot establish that the activity never occurred.

## Educational ATT&CK mapping

The labels below were reviewed against [MITRE ATT&CK® Enterprise v20.1, released 13 October 2026](https://attack.mitre.org/resources/versions/). The displayed tactic is one context per mapping. The application includes original associations and short identifiers, with no imported ATT&CK dataset. A mapped rule count measures annotations only.

| Rule | Technique | Tactic | Basis and limitation |
|---|---|---|---|
| CS-001, CS-011 | [T1110 Brute Force](https://attack.mitre.org/techniques/T1110/) | Credential Access | Repeated failures could reflect guessing. A threshold cannot establish intent. |
| CS-002, CS-003 | [T1078 Valid Accounts](https://attack.mitre.org/techniques/T1078/) | Initial Access | Review suspicious successful access or an explicitly labeled lab example. Neither verifies account misuse. |
| CS-004, CS-012 | [T1098 Account Manipulation](https://attack.mitre.org/techniques/T1098/) | Persistence | Account modifications merit checking for persistent access. Routine changes also match. |

## Local Sigma subset

See the [Sigma 2.1.0 specification](https://sigmahq.io/sigma-specification/specification/sigma-rules-specification.html) and [modifier reference](https://sigmahq.io/sigma-specification/specification/sigma-appendix-modifiers.html). This application implements a restricted dialect. Start with [the sample rule](../sample-data/log-sigma.yml) and [six synthetic SSH records](../sample-data/log-ssh.txt). Expect five matches for the custom rule, one CS-001 and one CS-002. The preview endpoint tests the bundled 24-hour lab separately. Its qualifying events differ from the six-line SSH exercise. A single-rule probe cannot measure recall.

* Require a title, a logsource map and a detection map with 1–12 named selections plus a condition. Each selection may be one field map or a list of 1–8 alternative maps. Each map allows 1–12 fields. Use `logsource: {}` for all events. Our exact case-insensitive bindings are product → source_type, category → event_type and service → process_name. Every supplied binding must match.
* Within a selection, all field tests must match. Lists of up to 16 literal values use OR. String operations support equality, `contains`, `startswith` and `endswith` after Unicode case folding. Numeric `gt`, `gte`, `lt` and `lte` apply to ports and bytes_out. Missing fields fail that test. `exists` evaluates presence of a normalized key, including a key carrying null or an empty string. Normalization usually inserts optional keys even when absent from the original input.
* `cidr` supports valid IPv4 and IPv6 network prefixes on source_ip or destination_ip with no host bits set. `cased` preserves case for equality or text tests. `all` requires at least two list entries and changes OR to AND. These two modifiers may accompany a single text operator, as in `message|contains|all|cased`. Numeric, existence and address operations must stand alone.
* Combine selection names with parentheses, `not`, `and` and `or` in descending precedence. `1 of select_*` or `all of select_*` expand to OR or AND over matching names. A prefix must start with a letter, end in one star, and select at least one name. The parser limits input to 64 tokens and expanded programs to 120 instructions. The unrestricted `of them` form remains unsupported.
* Supported fields are host, source_type, event_type, severity, event_code, message, source_ip, destination_ip, username, process_name, file_hash, domain, url, source_port, destination_port and bytes_out. See `_ALIASES` for Windows-style aliases. Regexes, value wildcards, arbitrary modifier chains, aggregation, keyword selections, placeholders, general Sigma correlations and external taxonomy translation are unsupported.
* Only UTF-8 YAML up to 16 KiB is accepted. A token preflight rejects anchors, aliases, tags and directives. A string-only loader rejects duplicate keys. The condition parser emits a bounded postfix expression, interpreted without code execution. Imported rule IDs derive from the YAML bytes. A new document is a separate rule. Source defaults to author or local import. License defaults to unspecified. Review rights before sharing any rule.

### A bounded example

This original training example uses only documentation addresses. Compare an event just inside the network to one outside it. Then change the username to the approved lab account.

```yaml
title: Synthetic sign-in review
logsource: {}
detection:
  select_origin:
    SourceIp|cidr: 192.0.2.0/24
  select_signal:
    - event_type: login_failed
    - EventID: 4625
  allow:
    TargetUserName: approved-lab
  condition: all of select_* and not allow
level: medium
```

## Compatibility checks

Run `uv run --frozen python -m scripts.rule_capabilities` for the [30 fixed examples](../benchmarks/stable/rules.json). The first eight retain the [follow-up results](../benchmarks/follow-up/rules.json). The script compares the observed outcome with the expectation and exits unsuccessfully on any mismatch. Rejections include explanations. An unavailable YARA worker aborts the probe. The examples measure only the local subset and give no conformance or field detection score.

| Family | Examples accepted | Examples refused |
|---|---|---|
| Sigma | Unicode case folding, IPv4 and IPv6 prefixes, numeric bounds, key presence, literal lists and named selection groups | Regexes, unknown fields, value wildcards, `1 of them`, non-network CIDR values |
| [YARA](DIGITAL-FORENSICS.md) | Single full-word or wide text, all literals, count thresholds | Arbitrary boolean logic, regexes, a three-byte literal, a threshold above the declaration count |
| [STIX 2.1](THREAT-INTELLIGENCE.md) | Inactive domain, IPv6 and file-hash round trips, single equality indicator | Markings, relationships, incompatible versions, revocation, compound patterns, mismatched address families |

Run `uv run --frozen python -m pytest -q tests/test_engine.py tests/test_parsers.py tests/test_pro_analysis.py tests/test_late_events.py tests/test_replay_scope.py tests/test_rule_capabilities.py` for regression checks.
