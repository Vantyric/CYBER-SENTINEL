# التقييم الداخلي للنسخة المحلية 1.1.0

من ٧٧ إلى ٨٨ ثم ٩١ ثم **٩٣ من ١٠٠**. يخص التقدير المختبر التعليمي. لا يقيس نسبة المتطلبات ولا يمنح اعتمادًا خارجيًا. بقي الهدف ٩٥ دون تحقق. الدليل في [الاختبارات](TEST-RESULTS.md) و[القياسات](PERFORMANCE-BENCHMARK.md) و[الحدود](KNOWN-LIMITATIONS.md).

| المجال | الدرجة | المستند والخصم |
|---|---|---|
| الوظائف | 19.5/20 | شُغّلت دورة التهيئة والتقرير والاستعادة. خصم نصف لأن إعادة الاستيراد تبدأ من أول الملف. |
| التصميم | 14.5/15 | جولة ومساعدة و١٦٨ حالة عرض. خصم نصف لبقاء النطق ومراجعة بعض التشخيصات. |
| الأمان والخصوصية | 13/15 | إبطال مفاتيح وجلسات وصلاحيات قضية. نقطة للمجال المشترك ونقطة لحماية التخزين والثقة المعتمدتين على المشغل. |
| البنية | 9/10 | استعادة محركين. نصف لتسلسل الكتابة ونصف لفصل الملف عن معاملة القاعدة. |
| الكشف والتحليل | 9/10 | توسيع السياق وقراءتان جديدتان وتقييم إحصائي قابل للإعادة. نصف للحدود واللهجات ونصف لغياب القياس الميداني. |
| الاختبارات | 9.5/10 | اختبارات الترقية والانقطاع وWindows. نصف للبيئات الغائبة والعمليات الفرعية خارج التغطية. |
| الأداء | 9/10 | حمل مختلط حتى مليون. نصف لكلفة المسح النصي ونصف لغياب تشغيل ممتد. |
| التوثيق والمحفظة | 9.5/10 | دليلان بالصور وتمارين وعرض. نصف لحاجة بعض حقول المجال إلى الرجوع للتنفيذ. |

تحسّن التقييم بنقطتين. نصف للتهيئة ونصف للمساعدة ونقطة لإتاحة سياق أوسع وأمثلة إضافية مع قياس عيوب النموذج. يلي ذلك تقييم الصيانة السابق.

---

# تقييم الإصدار المحلي 1.0.1 · 13 كانون الأول 2026

**91 من 100** وفق معيار المشروع التعليمي المحلي. هذا تقدير هندسي داخلي من منفّذي العمل بمساعدة Codex، مستقل عن نسبة التغطية وعدد المتطلبات. لا يمنح شهادة أمان أو تقييمًا مهنيًا لصاحب المشروع. تعرض [نتائج الاختبارات](TEST-RESULTS.md) الالتزامات التي استُخدمت، ويفصل إيصال الإصدار اختبارات الشجرة النهائية عن التاريخ.

| المحور | RC1 | RC2 | 1.0.1 | أساس الدرجة وسبب الخصم |
|---|---:|---:|---:|---|
| الوظائف | 16 | 19 | 19/20 | [استيراد خلفي وإعادة تشغيل](RELIABLE-IMPORTS.md) و[حجز واستعادة](RETENTION.md). خصم نقطة لغياب متابعة رفع جزئي وضيق نطاق دورة الاحتفاظ. |
| تجربة الاستخدام | 12 | 14 | 14/15 | [اختبار التعديل والتباين](../frontend/e2e/assurance.spec.ts) و[اتجاه النص](../frontend/src/records.test.tsx). نصف نقطة لعدم تأكيد النطق ونصف لوجود تشخيصات ومحتوى مصدر بلغته الأصلية. |
| الأمن والخصوصية | 10 | 12 | 13/15 | [سحب عضوية القضية](../tests/test_case_access.py) و[التوقيع](../tests/test_signatures.py). نقطة لحدود الموارد المشتركة ونقطة لحماية التخزين والثقة بالمفاتيح المعتمدتين على المشغّل. |
| البنية | 8 | 9 | 9/10 | [فصل الوحدات ومسار المعاملة](ARCHITECTURE.md). نصف نقطة لتسلسل الكتابة ونصف لاحتياج الخزنة وقاعدة البيانات إلى تسوية منفصلة بعد الأعطال. |
| الكشف والتحليل | 7 | 8 | 8/10 | [سياق الإعادة](../tests/test_replay_scope.py) و[الأحداث المتأخرة](../tests/test_late_events.py). نقطة للسياق واللهجات المحدودة ونقطة لغياب تقييم ببيانات ميدانية موسومة. |
| الاختبارات | 8 | 9 | 9.5/10 | [اختبارات عملية](../tests/test_import_process.py) و[مهام التحقق](../.github/workflows/ci.yml). نصف نقطة لبيئات التشغيل غير المتاحة وقصور قياس العمليات الفرعية. |
| الأداء والاستقرار | 7 | 8 | 9/10 | [تجربة المحركين](../scripts/benchmark_pro.py) و[انتظار الكتابة](../scripts/local_probe.py). نصف نقطة للمسح النصي ونصف لغياب أحمال ممتدة ومتنوعة. |
| التوثيق والمحفظة | 9 | 9 | 9.5/10 | [مئة سؤال](portfolio/INTERVIEW-GUIDE.md) و[خمسون تمرينًا](portfolio/LEARNING-GUIDE.md) و[العرض](portfolio/DEMO-WALKTHROUGH.md). نصف نقطة لاعتماد عقود بعض حقول JSON على قراءة التنفيذ. |
| المجموع | 77 | 88 | **91/100** | قبول النطاق المحلي وفق [سجل القبول](CLOSURE.md) و[الحدود](KNOWN-LIMITATIONS.md). |

لم تُسجّل درجة مستقلة لـ RC3 أو 1.0.0. زيادة ثلاث نقاط قياسًا إلى RC2 موزعة على الخصوصية والاختبارات والأداء والتوثيق. تبقى فئات التحليل والواجهة والوظائف عند سقفها السابق بسبب القيود الموضحة. الوصف التاريخي أدناه يخص وقت تدوينه.


## Historical internal candidate assessment

Local 1.0 uses the [acceptance ledger](CLOSURE.md), testing on the release tree and external CI receipts. The following score and deductions belong to RC2 only. They are historical and have no role in the current release decision.

The table below records RC2. The RC3 reliability work is described in [RELIABLE-IMPORTS.md](RELIABLE-IMPORTS.md) and [TEST-RESULTS.md](TEST-RESULTS.md). It has not been assigned a new numerical score. A test count or coverage percentage is not a percentage of project completion; the remaining release gates still apply.

The baseline scored 77/100. This rubric evaluates a local learning project, with scores assigned by the implementers. It cannot establish detection accuracy, employment experience, admissibility or production readiness.

| Area | RC1 | RC2 | Evidence and remaining deduction |
|---|---:|---:|---|
| Functions | 16 | 19/20 | [Import recovery, guided exhibits and hunt promotion](../tests/test_professional.py). No background resume or managed retention |
| Design | 12 | 14/15 | [Three passes and axe](../benchmarks/ui-review.md). Some English remains and screen readers need manual review |
| Security | 10 | 12/15 | [Role, receipt and restore checks](../benchmarks/postgres-recovery.json). One trust domain, unsigned anchors and native reader exposure |
| Architecture | 8 | 9/10 | [Schema and two database paths](DATA-MODEL.md). Writes still serialize |
| Detection | 7 | 8/10 | [Twelve signals and tested dialects](DETECTION-ENGINE.md). Bounded context, synthetic fixtures, no field calibration |
| Tests | 8 | 9/10 | [Regression and integration evidence](TEST-RESULTS.md). Native Mac Docker and Windows remain untested |
| Performance | 7 | 8/10 | [Reproducible multi-engine workload](PERFORMANCE-BENCHMARK.md). Single session and narrow mix, substring scans scale with data |
| Documentation | 9 | 9/10 | [Practical demonstration](portfolio/DEMO-WALKTHROUGH.md). Domain payload details still require reading source |
| **Total** | **77** | **88/100** | **Release candidate** |

The score assumes completion of the published measurement matrix. Check the release report against the raw data. The 90-point target remains open. [Remaining scope](KNOWN-LIMITATIONS.md) and [gates](../ACCEPTANCE-MATRIX.csv) are tracked separately.
