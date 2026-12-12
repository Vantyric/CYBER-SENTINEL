# Training lab

The lab turns ten questions into local investigations. It generates synthetic JSON Lines, a tiny in-memory capture and harmless text. It sends no traffic and requires no commercial feed. All analyst actions stay in the selected workspace.

## Set up a run

1. Follow the [quick start](../README.md) using a dedicated local data directory and an empty database. If you already chose the demo environment, check the **Synthetic lab** label and proceed directly to the exercises.
2. As an administrator, select **Training lab → Load synthetic data**. Read the confirmation before importing. The seed checks for existing events, assets, indicators and incidents and refuses to mix them with a new lab. Loading an already seeded workspace returns its existing scenario count. Keep operational data out of that workspace, including after initialization.
3. Open a scenario, read the question and write a tentative answer before selecting **Reveal reference answer**. Each response should name one supporting record, one uncertainty and one follow-up. The reviewer decides whether the task is complete. There is no automated grade.
4. For a fresh exercise, initialize another isolated workspace. Preserve any evidence or notes you need before retiring an earlier workspace.

## Exercise cards

All examples below are synthetic. Use the actual IDs and times displayed in your workspace.

| Scenario and goal | Investigation and question | Passing observation and model handoff |
| --- | --- | --- |
| 1. Sign-in burst · test a threshold | Look up CS-001 in Alerts, follow its event links and compare host, account, client and times. How many records qualify? | Cite five failures within five minutes sharing all three identifiers. “The group met the review threshold. Check for stale credentials.” |
| 2. The next sign-in · inspect chronology | Open CS-002 and order the supporting records. Does success prove misuse? | Show the three preceding failures and later success. “The account owner should confirm the successful session.” |
| 3. DNS in context · reconstruct a flow | Open exercise.pcap in Network analysis. Filter packets by DNS and inspect endpoints. Does DNS show execution? | Find two DNS records and match the directional flow. “Two queries appear in the fixture. No process evidence is present.” |
| 4. Indicator review · evaluate provenance | Find 192.0.2.99 in Threat intelligence. Compare its source, status and confidence with CS-006. Is this sufficient to escalate? | Cite the synthetic watchlist and one event. “The address matched an active exercise indicator. Confirm validity and context first.” |
| 5. Policy drift · check ownership | Open CS-010, inspect the event host and find the owner in Assets. Was the change approved? | Name the recorded owner and a missing approval record. “An observed change requires comparison with the change ticket.” |
| 6. Harmless marker · interpret YARA | Inspect marker.txt in File analysis. Record the matching rule and SHA-256. Is this a verdict? | Locate LabMarker. “A known training string matched. The file remains a harmless exercise.” |
| 7. Verify a copy · check custody | Open receipt.txt in Digital forensics. Compare the source digest and run Verify. What changed? | Identify the new check entry and compare SHA-256 with the [receipt procedure](DIGITAL-FORENSICS.md). “The copy matched the recorded receipt at review time.” |
| 8. Missing telemetry · reason about visibility | Inspect CS-005 and the last event for archive-01. Is the host offline? | Cite the stale timestamp and expected reporting flag. “The source is overdue. Check the collection schedule before assessing host state.” |
| 9. One case, two signals · avoid double counting | Open the sign-in case and compare the supporting event ID sets. Why can the total shrink? | Identify the overlapping IDs. “Two rules share observations. Review the distinct events before discussing impact.” |
| 10. Brief the reviewer · communicate limits | Select the sign-in case, create an incident report and compare its evidence reference to the receipt. What remains uncertain? | Identify the case, times, supporting evidence digest and next action. “The synthetic sequence warrants review. Session ownership remains unverified.” |

## Reproducibility

[lab.generate](../backend/lab.py) uses a private pseudo-random generator with seed 42 by default. The UI anchors times to the current UTC clock, so source bytes differ across fresh runs. Use a fixed anchor for an exact replay within one code and runtime version.

```sh
uv run python - <<'PY'
from datetime import UTC, datetime
from hashlib import sha256
from backend.lab import generate
when = datetime(2026, 12, 12, 12, tzinfo=UTC)
first = generate(when, seed=42)[1]
second = generate(when, seed=42)[1]
assert first == second
print(len(first.splitlines()), sha256(first).hexdigest())
PY
```

The seed calls the regular parser and detector. Training alerts use the event's time for the synthetic history. Normal imports record alert creation at analysis time. The Overview time window moves, so older examples may leave it. Clear time filters when following historical records.

Run `uv run python -m scripts.portfolio_check` to exercise the seed followed by a new SSH case in temporary SQLite. The [recorded run](../benchmarks/portfolio-check.txt) shows the observed seed, batch, duplicate, linkage, integrity and report results. For the interactive version follow the [interview demonstration](portfolio/DEMO-WALKTHROUGH.md).

## Guided investigation

Enable the teaching control to display the purpose and interpretation limits of each of the 14 sections. Each new card provides a mission, linked event and evidence IDs, questions, expected findings and a model report. Open the referenced exhibit and write down an observation separately from your interpretation. Compare it with the model only after answering. Explain why the multi-account pattern CS-011 and the subsequent account modification CS-012 need review. Try the same task in Arabic and English.

The recorded fresh trial held 2,625 events, 86 alerts, seven cases and eleven evidence records. An existing RC1 workspace keeps its exercises. Start with a new private data directory to reproduce this dataset.
