# سيناريوهات عرض CYBER SENTINEL

قل في البداية «أنا صاحب المشروع. تم التنفيذ بمساعدة Codex وأدوات الذكاء الاصطناعي. سأعرض عينة محلية مصطنعة، وأوضح ما يمكن استنتاجه منها». اذكر تجربة مارستها بنفسك فقط. اختر سيناريو واحدًا بحسب وقت المقابلة. الأزمنة خطة تقديم مقترحة وليست قياس أداء.

## قبل المقابلة

1. استخدم جذر نسخة الدراسة ومساحة خاصة جديدة مع بيانات التدريب والقواعد الافتراضية، وفق [دليل المختبر](../TRAINING-LAB.md). جهّز حساب تدريب إداريًا محليًا. أكمل تسجيل الدخول قبل مشاركة الشاشة، وأوقف عرض الإشعارات. أغلق الصفحات الخاصة.
2. جهّز [ملف الأسطر الستة](../../sample-data/log-ssh.txt) و[نتيجة النسخة المستقرة](../../benchmarks/stable/portfolio.json) و[المخططات](CODE-WALKTHROUGH.md). سجل وقت العينة `2026-12-11T09:00:00Z` إلى `09:00:49Z`. استخدم `host:lab-gateway` بلا قيد زمني في الأحداث والتنبيهات.
3. في العرض القصير أنشئ القضية والدليل والتقرير مسبقًا باتباع عرض الدقائق السبع. في العرضين الأطول ابدأ بمختبر جديد قبل رفع الملف. لا تحذف مشاهدات قديمة لتكرار العرض.
4. لا تَعِد بأرقام سلاسل ثابتة. قارن الإحصاءات والروابط والبصمة في السياق نفسه. جهّز عرضًا بديلًا مسبقًا للأدلة النصية عند تعثر الواجهة.

## ٣ دقائق · للمسؤول عن التوظيف

| الزمن | ما تعرضه | ما تقوله |
| --- | --- | --- |
| 00:00–00:25 | نظرة عامة تحمل علامة المختبر الاصطناعي | «أريد أن يتمكن مراجع آخر من معرفة سبب التنبيه والعودة إلى الأدلة التي بنيت عليها القضية». |
| 00:25–01:00 | الأحداث، ثم ابحث بالمضيف واعرض الأقدم أولًا | «استورد المختبر ست ملاحظات في 49 ثانية من وقت السجل. نرى خمس محاولات غير ناجحة ثم قبول دخول». |
| 01:00–01:40 | افتح التنبيهين واعرض مراجع الأحداث | «القاعدة الأولى استندت إلى خمسة، والثانية إلى أربعة. تتقاطعان في ثلاثة، لذلك تبقى ست ملاحظات مميزة». |
| 01:40–02:25 | افتح القضية المُعدّة وسجل الحيازة وبصمة نسخة الدليل | «نحتفظ بالقرار والروابط. نراجع تطابق النسخة مع بصمة الاستلام، وتحتاج صحة المصدر إلى إثبات إضافي». |
| 02:25–03:00 | افتح تقرير القضية واختتم بنقطة معلّقة | «سأسأل عن صاحب الجلسة وأقارن بسجل مستقل. المنصة للتدريب المحلي، والأحداث مشتركة في مساحة العمل». |

## ٧ دقائق · للمحلل

| الزمن | الفعل المرئي | نقطة التحقق |
| --- | --- | --- |
| 00:00–01:00 | من **الأحداث** اختر **استيراد سجلات** و`ssh` ثم العينة. انتظر النتيجة، وأعد رفع الملف ذاته كاستيراد جديد | جرى قبول 6 في الأولى وظهور تنبيهين، ثم 6 مكررة بلا إضافات. إن ظهرت مكررات منذ البداية فاشرح أن العينة موجودة وانتقل للسجل. |
| 01:00–02:00 | أزل المرشحات، وابحث بالمضيف في الأحداث واختر ترتيب الأقدم. قارن الوقت المحلي مع حقل `timestamp` | المدة 49 ثانية بحسب ساعة الحدث. وقت إدراجه في القاعدة مختلف. |
| 02:00–03:10 | في التنبيهات ابحث بالمضيف. اقرأ سبب `CS-001` و`CS-002`، وسجّل رقم كل تنبيه | استخدم رقم الصف الصحيح عند إنشاء القضية. معرّف القاعدة يخص نوع الإشارة. |
| 03:10–04:20 | من **الحوادث** اختر **إنشاء**. أدخل `Synthetic SSH review` واربط رقمي التنبيهين بفاصلة. أضف مهمتي مراجعة الوقت وتأكيد الملكية | افتح القضية واحسب اتحاد المعرّفات. اكتب قرارًا بالتريث إلى أن يتضح سياق الجلسة. |
| 04:20–05:35 | اختر **إضافة دليل** من القضية وارفع العينة مع المصدر `Local training fixture`. افتح السجل في الأدلة الرقمية واختر التحقق ثم تصدير سجل الحيازة | قارن `SHA-256` ببصمة الملف المنفصل. اشرح أثر خطوة التحقق على السلسلة، وحدود ما تثبته. |
| 05:35–07:00 | من القضية اطلب تقريرًا وتأكد من مورد `incidents` ورقم القضية، ثم افتح النتيجة في التقارير | اعرض علامة التدريب ومراجع الدليل والبصمة. اختم بتفسير بديل مشروع وبخطوة تحقق من مصدر مستقل. |

لحساب البصمة محليًا في macOS من جذر المشروع استخدم `shasum -a 256 sample-data/log-ssh.txt`. للفحص المستقل مرّر إلى [أداة التحقق](../../scripts/verify_evidence.py) مسار إيصال الحيازة المنزّل وملف العينة. ملف الحيازة العادي لا يحمل توقيع Ed25519. راجع [دليل التوقيع](../SIGNING.md) لحزمة التوقيع المستقلة.

## ٢٠ دقيقة · مقابلة هندسية

| الزمن | الشاشة أو الملف | برهان تقني أو سؤال تفاعلي |
| --- | --- | --- |
| 00:00–01:30 | [المخطط المعماري](CODE-WALKTHROUGH.md) والواجهة باللغتين | عرّف حدود الجهاز ومساحة العمل الواحدة. اسأل أين ينبغي أن تبقى ملفات الأدلة الخاصة. |
| 01:30–03:30 | ارفع العينة، ثم افتح الإعدادات وسجل الاستيراد وقارن بمحاولة ثانية | ميّز نقل الملف وقبول المهمة والتثبيت. قارن `attempt_id` بمدخل المصدر وبصمته. |
| 03:30–05:30 | افتح [sendLog](../../frontend/src/importer.ts) و[submit وexecute](../../backend/jobs.py) ثم [فرع الإعادة](../../backend/pipeline.py) | وضّح الفرق بين إغلاق المتابعة وإلغاء مهمة، وكيف يتفادى العامل إعلان نتيجة لم يتأكد منها. |
| 05:30–07:30 | الأحداث والتنبيهات و[الشروط](../../backend/engine.py) | توقّع عدد الروابط قبل فتح التنبيه الثاني. علّل ترتيب الوقوع وضرورة أسبقية الفشل زمنيًا. |
| 07:30–09:30 | أنشئ القضية من التنبيهين كما في العرض السابق. افتح مخطط العلاقات والدالة [link](../../backend/operations.py) | تتبع تسعة روابط في `alert_events` وستة في `incident_events`. اسأل كيف تُمنع ازدواجية المعرّف في القضية. |
| 09:30–11:00 | شاشة أعضاء القضية و[visible وpresent](../../backend/access.py) | فرّق بين مدير القضية والمكلّف بها، وبين دور المنصة وعضوية القضية. الأحداث الأساسية تظل مشتركة. |
| 11:00–13:00 | أضف الدليل وتحقق منه وصدّر إيصالًا. اعرض [حالات التوقيع](../../backend/seal.py) | تحقق من البصمة خارج التطبيق واشرح الفرق بين إيصال متسق وتوقيع موثوق وإثبات تاريخ الاقتناء. لا تعرض مواد مفاتيح أو بيانات اعتماد. |
| 13:00–14:30 | تقرير قضية ثم تحقق إضافي من الدليل ثم تقرير جديد | قارن رأسي الحيازة مع ثبات بصمة الملف. احتفظ بالتقرير الأول لشرح معنى اللقطة. |
| 14:30–16:00 | افتح `exercise.pcap` و`marker.txt` في بيئة العرض | فرّق بين ملخص حزم عينة غير متصلة وتدفق حي، وبين تطابق حرفي وحكم نهائي على ملف. |
| 16:00–17:30 | افتح الدرس 14 في [مختبر التدريب](../TRAINING-LAB.md) و[اختبار الوصول المتأخر](../../tests/test_late_events.py) | اشرح الفرق بين آخر مجموعة مطابقة والدعم التراكمي، وأظهر موضع اختبار الاحتفاظ بقرار المحلل. |
| 17:30–19:00 | [ناتج العرض المستقر](../../benchmarks/stable/portfolio.json) و[منهج الأداء](../PERFORMANCE-BENCHMARK.md) | حدد الحجم والقاعدة والقياس قبل ذكر أي رقم. بيّن أثر وجود كاتب واحد على زمن انتظار كتابة أخرى. |
| 19:00–20:00 | [سجل الحدود](../KNOWN-LIMITATIONS.md) ومثال واحد مارسته إن وجد | لخّص ما أثبتّه، وما بقي مجهولًا، وما يلزم قبل الانتقال إلى تشغيل أوسع. إذا لم تقس نتيجة بنفسك انسبها إلى سجل المشروع. |

## إذا تعذر العرض المرئي

نفّذ `uv run --frozen python -m scripts.portfolio_check` من جذر نسخة الدراسة الخاصة أو استخدم السجل المحفوظ مع ذكر أنه سابق. اعرض `first_batch` و`replay` و`supporting_events` و`verified`. يختبر البرنامج واجهة API المتزامنة في عملية محلية بقاعدة مؤقتة. لا تستنتج منه نجاح متصفح بعينه أو وظيفة متابعة الخلفية. يمكنك الإشارة إلى [اختبار المتصفح](../../frontend/e2e/console.spec.ts) و[نتائج التنفيذ](../TEST-RESULTS.md) للتمييز بين المسارين.

<!-- english -->

## Seven-minute demonstration | Two alerts, one case

Prepare a fresh local training workspace using the [lab guide](../TRAINING-LAB.md). Use a disposable administrator account to demonstrate all permissions. Keep account creation and credential entry off screen. The repository contains the [six-line fixture](../../sample-data/log-ssh.txt). Use it once per new workspace with the original built-in rules enabled. Leave custom rules until after the demonstration.

### 00:00–01:00 · Import

Open **Events → Import logs**, choose `sample-data/log-ssh.txt`, select `ssh` and import. Open the teaching hint, then the attempt history. Show the accepted, rejected and alert counts. In the [recorded run](../../benchmarks/stable/portfolio.json) six rows were accepted, none rejected and two alerts created. Import again to show six duplicates and zero new alerts. If the first attempt already reports duplicates, continue with the existing observations.

### 01:00–02:00 · Explain the observations

Clear the time and status filters. Search Events for `host:lab-gateway` and choose **Oldest first** under Filters. The file spans 09:00:00 through 09:00:49 UTC on 11 December 2026. Local display time can differ. Inspect the normalized username, source IP and import fingerprint. Show the fifth failure and the later success. The hypothesis is that the successful session needs confirmation.

### 02:00–03:10 · Compare rules

In **Alerts** search `host:lab-gateway`. Record the numeric alert IDs alongside their rule IDs. CS-001 links five failures and CS-002 links the last three qualifying failures and a success. Ask the reviewer how many distinct events support the two findings. The answer is six because three are shared. A legitimate user recovering access is one possible explanation.

### 03:10–04:20 · Build the case

Choose **Incidents → Create**. Enter **Synthetic SSH review**, select **Investigation**, add both numeric alert IDs separated by a comma and enter the tasks **Check time, Confirm with owner**. Open the new case. Compare the six event links with the two alert links. In **Update**, record the decision “Review session ownership before escalation.” Mark the clock task complete after checking the timestamps. Use the timeline to distinguish occurrence and ingestion times.

### 04:20–05:35 · Attach and verify

From the incident choose **Add evidence**. Select the same log and set **Source** to **Local training fixture**. Open the new copy in **Digital forensics**, choose **Verify** and compare the result and custody entry against a separate digest.

```sh
shasum -a 256 sample-data/log-ssh.txt
```

Download the custody manifest and run `python3 scripts/verify_evidence.py <downloaded-file> sample-data/log-ssh.txt` with its actual path. Explain how a separately kept checksum can detect replacement. Use the exact bytes you uploaded. A line-ending conversion can change the digest. Explain that the check only compares the current copy with intake. No real endpoint was contacted.

### 05:35–07:00 · Hand off

Return to the case and choose **Report**. Confirm that the resource is **incidents** and the target is the numeric case ID. Open the saved result in **Reports** and show its synthetic-data field, case references, evidence ID and digest. Use **Print / PDF** if a local copy is needed. Avoid sharing unrelated records through a broad export.

Close with this assessment. “The synthetic sequence crossed two review thresholds. Six distinct events support the case. We would ask the account owner to verify the session and review an independent access record before drawing a conclusion.”

#### If the browser is unavailable

Run `uv run --frozen python -m scripts.portfolio_check` from the checkout. It calls the API in process with a new temporary database and random credentials. It checks duplicate suppression, case membership, evidence verification and the report digest. It leaves the presentation database untouched. This is an API demonstration only.
