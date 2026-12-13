# Correlation and replay

A late sign-in can still supply context for a previously imported account change. [The pipeline](../backend/pipeline.py) selects candidate observations by insertion order. [The rules](../backend/engine.py) evaluate that bounded set in UTC event order, breaking ties by local event ID. A successful sign-in at the exact time of the account change cannot establish precedence.

## Operator settings

The default limits are unchanged. Set these environment variables in the process that imports records or serves the API. Restart the local service after changing its environment. Use ordinary decimal digits without separators. Values outside the supported range fail initialization rather than silently shrinking the review window.

| Variable | Default and minimum | Maximum | What is counted |
|---|---:|---:|---|
| `SENTINEL_HISTORY_LIMIT` | 5,000 | 20,000 | Prior eligible sign-in and account-change rows outside the current batch |
| `SENTINEL_RESCAN_LIMIT` | 25,000 | 50,000 | Latest inserted events across all types in a manual rescan |

For a stopped, disposable SQLite workspace that is already initialized, run the following in its configured environment.

```sh
SENTINEL_HISTORY_LIMIT=10000 SENTINEL_RESCAN_LIMIT=30000 uv run --frozen cyber-sentinel serve
```

Expanding the limits increases memory demand and single-writer occupancy. The database reader requests 256-row chunks and discards the raw source document from the in-memory rule view. Stored event data remains intact. Normalized events, active rules and findings still consume memory. The event count times the enabled rule count must stay at or below 1,500,000. More than 10,000 matches abort the operation. Use a separate copy of a small, authorized dataset first.

## How to interpret the selection

1. A new import includes its own batch plus eligible historical context. For identity events, the lookback and lookahead are 15 minutes around the batch's earliest and latest identity observations. Up to 100 distinct identity hosts narrow this history to those hosts. The query uses both directions for late inputs. A duplicate-only import does not rerun the rules.
2. A manual **Run rules** action selects the latest stored events by row ID. The current batch is not a separate input. Both modes supplement up to 200 expected hosts with each host's latest non-future record.
3. Inspect `replay.limit`, `selected`, `truncated` and `expected_hosts_truncated`. An extra eligible row triggers truncation. Expected-host additions and incoming records do not increase `selected`. A false truncation flag cannot prove full historical coverage.
4. Compare event IDs, rule version, supporting observations and timestamps. A new match can add evidence to an existing alert without changing an analyst's decision. An earlier report stays frozen. Record a fresh report when review is complete. See [replay semantics](DETECTION-ENGINE.md#replay-boundaries) for rule-specific windows.

## Reproduce the cutoff

Run `uv run --frozen python -m pytest -q tests/test_late_events.py tests/test_replay_scope.py` with both settings initially unset. [The SQLite experiments](../tests/test_late_events.py) use original synthetic observations.

| Scenario | Default | Expanded |
|---|---|---|
| One account change behind 5,000 eligible observations. A matching sign-in arrives exactly 900 seconds earlier in event time. | The change is outside batch history. | A limit of 5,001 includes it and CS-012 links both records. |
| Two sign-ins, 24,997 unrelated rows, then two account changes. CS-012 is re-enabled before replay. | The last 25,000 events include the second sign-in. One pair matches. | A limit of 25,001 restores the first pair. The earlier finding retains its original receipt. A second replay creates zero new alerts. |

These cases establish selection behavior on a known fixture. They do not measure field recall or guarantee equivalent outcomes for arbitrary batch order. Replaying under a larger limit can add durable findings. Returning to the default will not undo them.

افحص قيمة `limit` الفعلية في سجل الاستيراد. إذا ظهر `truncated` فقد خرج سياق من النطاق المحدّد. جرّب توسيع النطاق في نسخة تدريب منفصلة وراجع وقت كل حدث، ثم قارن الروابط وقرارات المحلل قبل كتابة تقرير جديد.
