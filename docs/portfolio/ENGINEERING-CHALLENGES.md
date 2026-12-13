# تحديات التصميم وكيف تشرحها

اختر حالة من الجدول. افتح الاختبار واقرأ الشرط القابل للملاحظة أولًا، ثم راجع مسار التنفيذ وحدود الضمان. التحديات هنا تشمل مفاضلات تصميم وحالات اختبارات انحدار. تفاصيل تاريخ الإصلاحات في [السجل](../../BUG-REGISTER.csv).

| المسألة | قرار التنفيذ | ما يمكن عرضه | القيد |
| --- | --- | --- | --- |
| إعادة رفع المحتوى | يفصل [pipeline.ingest](../../backend/pipeline.py) هوية المصدر والأحداث عن المحاولة | [التجربة المسجلة](../../benchmarks/stable/portfolio.json) تعطي ستة أحداث ثم ستة مكررات | قد تتشابه ملاحظات مستقلة تفتقد معرّف المصدر |
| مدخل محفوظ وقرار قاعدة البيانات | تراجع [jobs.Manager](../../backend/jobs.py) مصير الصف عند غياب تأكيد التثبيت | [حالات فشل التثبيت](../../tests/test_import_commit_failures.py) تميز الفشل عن ضياع الرد | إعادة جدولة المعلّق تستعمل الملف كاملًا |
| اتساق العنوان بين البحث والحدث | تُستخدم [canonical_ip](../../backend/parsers.py) لمقارنة التمثيلات المختلفة على أساس موحد | [اختبار التصفية والبحث المحفوظ](../../tests/test_search_totals.py) يقارن IPv4 الممثل داخل IPv6 وصيغ IPv6 | المرشح الدقيق يختلف عن المطابقة النصية الحرة |
| سياق بين الدفعات | تجمع [correlate](../../backend/pipeline.py) سياقًا محدودًا وتلحق الدعم بقرار المراجع | [اختبارات التأخر](../../tests/test_late_events.py) تتعقب القرار والروابط | قد يقتطع حد الاختيار ملاحظة لازمة |
| تغير الصلاحية بعد حفظ التقرير | تربط [sources وvisible](../../backend/access.py) اللقطة بمواردها وتعيد تقييم الرؤية | [اختبارات العضوية](../../tests/test_case_access.py) تربط النتيجة بنطاق القضية | تبقى الملاحظات الخام مشتركة داخل مساحة العمل |
| تغيّر الحيازة دون تغيّر الملف | يقارن [examine](../../backend/assurance.py) الإيصال الحالي بنقطة التحقق | [فحوص الإيصال](../../tests/test_signatures.py) تفصل الثقة عن سلامة النسخة | توقيع سابق صحيح قد يخص سجلًا أقدم |
| انتظار الكاتب | تتسلسل الكتابات داخل العملية نفسها، وتُرسل إشارة الإلغاء منفصلة | [سيناريوهات الاستيراد](../../tests/test_import_jobs.py) و[منهج القياس](../PERFORMANCE-BENCHMARK.md) | لا يمكن تعميم الأداء على عدة عمليات خادم |

للعرض، اشرح الحالة التي تحققت منها فعليًا وتجنب صياغة هذه القرارات كخبرة وظيفية شخصية. ابدأ من [وصف المشروع](PROJECT-OVERVIEW.md) ثم راجع [مصفوفة المهارات](SKILLS-MATRIX.md).

<!-- english -->

## Engineering challenges and evidence

The entries distinguish observed failures from design tradeoffs. Reproduce them on synthetic inputs in an isolated workspace.

### macOS worker limits

**Observed failure.** The initial YARA smoke check rejected the harmless marker. Running the worker separately isolated a `ValueError` while applying a Darwin data-segment limit. The OS reported an unlimited existing value yet rejected explicit lower limits during development.

**Change.** The [worker](../../backend/yara_worker.py) applies an address-space ceiling on Linux. On macOS it uses input limits, restricted rule syntax, CPU and wall-clock limits. Its parent passes bytes through stdin and receives only matching rule names.

**Evidence.** Run `uv run --frozen python -m pytest tests/test_analysis.py -k 'yara or timeout'`. The suite checks matches, disabled rules, rejected syntax, duplicate names and the parent timeout path. A mocked timeout verifies error handling only. It cannot prove complete process isolation.

### Counting evidence once

**Observed condition.** In the [API replay](../../benchmarks/stable/portfolio.json), two findings reference five and four observations. Three of those IDs appear in both lists. Summing alert evidence counts would overstate the unique observations by half.

**Change.** [The case linker](../../backend/operations.py) takes the union of event references before creating relationship rows. [The exercise](../../scripts/portfolio_check.py) compares the resulting set with all six events returned by the host query. Importing the same six lines again produces six duplicates.

**Remaining limit.** An upstream source with no stable event ID can emit truly identical observations. A fingerprint implements a deduplication policy. The underlying real-world identity can remain uncertain.

### Preserving context in a bounded replay

**Tradeoff.** Reading the entire history at every import makes latency depend on unrelated old data. Reading only a new batch misses an earlier sign-in sequence. [The pipeline](../../backend/pipeline.py) includes selected prior authentication records and last observations for expected hosts, then sorts the selected data by event time.

**Evidence.** Inspect feedback from `uv run --frozen python -m pytest tests/test_engine.py -k 'boundary or sequence or replay'` and compare the [local workload measurements](../PERFORMANCE-BENCHMARK.md). The benchmark separates an indexed lookup from a broad text scan. The [multi-client harness](../../scripts/benchmark_pro.py) measures a bounded synthetic workload.

**Remaining limit.** A late event can fall outside the selected history. A future implementation could persist per-group state and measure accuracy against long, shuffled sequences.

### Preventing accidental disclosure through derived data

**Review finding.** A role denied direct access to an evidence record could otherwise see information copied into a saved report. The [authorization function](../../backend/auth.py) restricts report access for Viewer. [The export cleaner](../../backend/search.py) recursively omits selected sensitive fields.

**Verification exercise.** Read the [case regression tests](../../tests/test_case_access.py) and explain how authorized sources are checked again when a snapshot is displayed. Redaction does not remove every identifier automatically.
