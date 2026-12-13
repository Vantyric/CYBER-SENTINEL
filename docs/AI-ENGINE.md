# Local anomaly lab · مختبر الشذوذ المحلي

**Experimental.** An analyst can rank recent five-minute host windows for review, find the most similar earlier observation and see which measurements affected the ranking. The command runs offline in the existing Python environment. It neither reads the running database nor writes model files. It cannot edit an alert, determine intent, identify a person or approve a response.

## Try it with a training workspace

From Events in a seeded lab, clear the filters and download JSON. Keep the file in a private directory outside the checkout. With the project dependencies installed, run these commands in the source root. Substitute your own file path in the second command.

```sh
uv run --frozen --offline python -m scripts.anomaly_lab evaluate
uv run --frozen --offline python -m scripts.anomaly_lab score "/path/to/sentinel-events.json"
```

The first command generates the [evaluation](../benchmarks/ultimate/anomaly.json) again, with new timings. The second learns a separate model from the earlier portion of your file. It ignores the synthetic evaluation threshold. No paid service, downloaded weights, accelerator, separate ML runtime or external API is needed. The model is discarded on exit.

### How to read a result

1. Check `events` against the export length. A single normal export can cover just the first 200 events. Five-minute bins at either edge may be incomplete. Filters and missing telemetry can distort every comparison.
2. Compare `reference_medians` with `recent_medians`. In `clusters`, compare each group's share of earlier and recent occupied windows using the two separate totals. Three groups of similar measurements can emerge even in ordinary traffic. Their numbers are local to one fit.
3. Open `top_windows[0]`. Its `positions` point to one-based row numbers **in this exact JSON array**. Find the local event IDs in those rows. Compare them with `nearest_reference_positions`. This neighbor may come from a different host. A lower `standardized_distance` indicates closer measurements.
4. Review `observed` and `score_drop_at_reference_median`. A positive drop means that replacing just this feature with its earlier median reduced the isolation score. Interacting features can produce unrealistic replacements. These differences do not add up to a probability or establish causality.
5. Document the strongest ordinary explanation and look for supporting evidence. The command always lists up to ten recent windows, even if every window is routine. Never base containment or an accusation on the score.

The JSON output omits raw text, addresses, names and identifiers. Treat positions, aggregates and any saved output as private. The input can still carry private data. Run only on authorized local copies. Do not post exports in issues.

## Method and limits

[Implementation](../backend/anomaly.py) · [Evaluator](../scripts/anomaly_lab.py) · [Tests](../tests/test_anomaly.py)

- Input is a regular UTF-8 JSON array of 1–2,000 Events rows, at most 4 MiB. Use unique positive integer IDs from one workspace, exact nonblank host and event type strings, and ISO timestamps with offsets. A missing source or missing outbound byte count contributes no value. Invalid, duplicate or incomplete required entries stop the run with a position. Duplicate object fields and malformed JSON stop parsing.
- Group by exact host and UTC time, rounded **down** to a five-minute boundary. The five features are event count, distinct nonempty source IP strings, failed sign-ins, account or security changes and the natural logarithm of one plus total outbound bytes. Empty intervals are absent. Source identity, host name, raw content and timestamps are excluded from the feature vector.
- Sort distinct occupied times, assigning the first floor of 80% to the reference set. All hosts at the same time stay on the same side. At least five times, 16 earlier host windows and two distinct earlier vectors are required. If this fails, use a broader training selection. Do not duplicate rows to satisfy the minimum. A recent-only shift on a feature that never varied earlier may go unnoticed.
- Fit 64 independent random isolation trees with seed 1327. Each samples up to 128 past windows without replacement, divides a varying feature at random and stops at the ceiling of log base two of sample size. Unsplit leaves receive the finite harmonic mean path correction. The score is two raised to the negative mean corrected path length divided by the sample correction. Short paths have higher scores. No labels enter training.
- Similarity uses Euclidean distance divided per feature by its reference population standard deviation, floored at one. Descriptive k-means uses this distance with up to three farthest-first starting points and at most 16 updates. Only earlier vectors fit the centers. The trend and clustering views have no measured task accuracy.
- Local scores can shift with sampling, maintenance, host mix, incomplete clocks or contamination of past observations. There is no automatic case summarization, supervised incident priority model, user tracking or background inference. The separate in-app statistics remain descriptive.

## Evaluation and comparison

The synthetic generator assigns four possible changes in activity before drawing event values. Its labels describe injected shifts, **not confirmed security incidents**. Samples are 16 windows per synthetic host. The three cohorts use distinct seeds and disjoint host identifiers. The model and comparator fit on 1,024 routine windows from 64 hosts. For each model, a threshold is selected only on the 384 validation windows from 24 hosts, including 42 shifts. The selection maximizes F1 while keeping equal scores together, breaking ties by fewer false positives and then higher threshold. Both thresholds are fixed before scoring 768 test windows from another 48 hosts, including 111 shifts. The comparator uses the largest absolute standardized deviation among the five features.

| Held-out result | Isolation Forest | Simple comparator |
|---|---:|---:|
| Validation threshold | 0.571188 | 3.269531 |
| Validation F1 | 0.623656 | 0.593750 |
| Test true positives / true negatives | 67 / 607 | 48 / 650 |
| Test false positives / false negatives | 50 / 44 | 7 / 63 |
| Test precision | 0.572650 | 0.872727 |
| Test recall | 0.603604 | 0.432432 |
| Test F1 | 0.587719 | 0.578313 |
| Fit time, ms | 8.1847 | 1.0723 |
| One score p50 / p95 / p99, µs | 14.375 / 18.042 / 22.458 | 0.458 / 0.500 / 0.500 |
| Peak traced Python bytes, fit and score | 310,464 | 76,936 |

In this run the forest found 19 additional shifted windows at the cost of 43 additional false positives. It flagged 24 of 34 volume shifts, 21 of 24 failure shifts, 18 of 24 change shifts and just 4 of 29 transfer shifts. With limited review capacity the simpler comparator may be preferable. The small F1 difference in one generator and one seed set does not demonstrate a reliable improvement in the field.

Measurements come from one local arm64 macOS run on Python 3.13.14. Timing uses the nearest rank of one call per precomputed test vector, excluding I/O, aggregation, clustering, explanations and startup. A separate allocator run measures Python allocations during fitting and scoring, excluding existing inputs and total process memory. Reproduce with the evaluator above. The JSON also records seeds, data fingerprints, confusion counts and shift-level results. Future model selection needs a new untouched test cohort. Reusing this public fixture for selection would invalidate that comparison.

For background, consult the [Isolation Forest algorithm description](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html), [k-means overview](https://scikit-learn.org/stable/modules/clustering.html#k-means) and [Python memory tracing reference](https://docs.python.org/3/library/tracemalloc.html). This implementation uses the Python standard library and defines its own score direction and initialization.

## تجربة بالعربية

صدّر ملف JSON من قسم الأحداث في مختبر اصطناعي، ثم شغّل الأمر الثاني أعلاه على نسخة محلية خاصة. إذا كانت البيانات قليلة، وسّع الفترة أو أزل مرشحات البحث. يحتاج الأمر إلى خمس فترات زمنية مشغولة على الأقل و١٦ نافذة سابقة متنوعة عبر الأجهزة. يحتسب كل نافذة مدتها خمس دقائق بتوقيت UTC لكل جهاز على حدة. يمكن أن يقتصر الملف على أحدث ٢٠٠ حدث، لذلك راجع حدود العينة.

اقرأ أرقام الصفوف في `positions` بدءًا من ١ ضمن ملف التصدير نفسه. ارجع إلى الصفوف الأصلية وقارنها بأقرب مثال سابق في `nearest_reference_positions`. تبيّن القيم الموجبة في `score_drop_at_reference_median` مقدار انخفاض الدرجة عند استبدال سمة واحدة بوسيطها السابق. قد تكون هناك تفسيرات اعتيادية مثل صيانة مجدولة أو اختلاف عدد الأجهزة. يحتفظ البرنامج بالمخرجات على الشاشة فقط، إلا إذا حفظتها بنفسك.

في مجموعة اختبار اصطناعية من ٧٦٨ نافذة رصد النموذج ٦٧ تغيرًا وفاته ٤٤ تغيرًا وسجّل ٥٠ إنذارًا كاذبًا. رصد الأسلوب الأبسط ٤٨ تغيرًا وفاته ٦٣ وسجّل ٧ إنذارات كاذبة. تختبر الأرقام هذا المثال الاصطناعي وحده. لا تقيس الدقة الميدانية ولا تبرّر اتخاذ إجراء تلقائي. تبقى حالة النموذج تجريبية.
