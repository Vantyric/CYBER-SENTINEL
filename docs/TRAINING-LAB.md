# Training lab · مختبر التدريب

The console offers 30 bilingual investigations in a dedicated synthetic workspace. The original ten exhibits support exercises 1–10. Exercises 11 and 12 incorporate the two [follow-up EVTX investigations](AFTER-RC3.md) once. Exercises 13–30 use new questions, downloadable fixtures, the saved lab cases and offline operator tools. Each card states the objective, difficulty, steps, questions, hint, expected findings, limits and a completion criterion. Reading a reference answer does not award a grade.

## ابدأ بالمختبر

1. [ثبّت التطبيق](../README.ar.md) وشغّله بمجلد تدريب منفصل عن عملك. اختر تهيئة المختبر التجريبي أو ادخل كمدير في مساحة فارغة وافتح **مختبر التدريب ← تحميل البيانات الاصطناعية**. تأكد من ظهور «مختبر اصطناعي» قبل تنفيذ أي تمرين. احتفظ بسجلاتك الفعلية في مساحة أخرى.
2. إذا كان مختبر المتابعة يحتوي على البطاقات العشر الأصلية، خذ نسخة تشغيلية احتياطية ثم اختر تحميل البيانات الاصطناعية مرة واحدة لترقية البطاقات. يحتفظ التطبيق بأرقام الأحداث والأدلة والحوادث السابقة ولا يعيد استيراد الدفعة. تبقى الترقية اختيارية. عند اختلاف مجموعة البطاقات عن النسخة المعروفة استخدم مختبراً جديداً.
3. اختر العربية أو الإنجليزية، وابحث باسم التمرين أو رقمه أو اختر المستوى. تعرض الصفحة الأولى حتى 25 بطاقة. استخدم **التالي** لبقية البطاقات. تُعرض التمارين المرتبطة بالحوادث التي تملك صلاحية قراءتها، ويتطلب الوصول إلى معروضات الأدلة دوراً أعلى من المشاهد. يتاح المنهج الكامل في مختبر المدير الجديد.
4. افتح البطاقة واكتب فرضيتك. افتح المعروضات من الروابط أسفل البطاقة وعد عبر **العودة للسجل السابق**. توفر بعض البطاقات زر **تنزيل العينة**. استورد العينة من الصفحة المحددة في الخطوات. أزل قيود الساعات الأخيرة للأحداث ذات التوقيت الثابت. يُعرض الوقت بتوقيت الجهاز ويحتفظ JSON بالوقت الأصلي الموحّد.
5. دوّن أرقام السجلات والبصمات المطلوبة ومعلومة تظل مجهولة. اكشف الإجابة بعد الاستقصاء وقارنها بمعيار الإكمال. يقيّم المتدرّب أو المراجع الملاحظات والتفسير يدوياً. لا يقيس عدد التنبيهات جودة الإجابة.
6. تستخدم الأوامر جذر المشروع. لا تُدخل مفاتيحك أو بياناتك الحقيقية في المختبر. استخدم مفتاحاً مؤقتاً مع أداة التوقيع على جهاز معزول، وحدّد المتغير `D` بمسار مطلق لمجلد خاص خارج Git. في التمرين 26 احفظ التعليمات والنتائج قبل إيقاف الخدمة. استخدم قاعدة SQLite التجريبية فقط ومجلداً جديداً للاستعادة.

## Running the course

Follow the [installation guide](../README.md). Use a new private data directory, the default rules and a separate database. Select **Training lab → Load synthetic data** as administrator or initialize a disposable demo. The seed refuses to add events to workspaces that already contain operational events, assets, indicators or cases. The **Synthetic lab** badge identifies a seeded workspace. Keep production material out of it permanently.

A follow-up workspace with the ten original linked cards can be updated explicitly with **Load synthetic data** after a [private backup](RESTORE-GUIDE.md). This updates the recognized cards in place and adds twenty. Existing exhibits, events, reports and cases are reused. The operation is idempotent on the full course. Use a fresh lab for unrecognized older sets or to repeat experiments from the original state. No background update runs on application startup.

Use the language control at any time. The course searches both languages and supports level filters and pagination. An administrator can see the whole course. Other analysts see only cards for their authorized cases. Viewer accounts cannot open the evidence-based exercises. Some exercises require an administrator, a separate operator machine or offline work. Keep notes outside the application before stopping a lab.

For each investigation, inspect the related records, note the observations, then choose **Reveal reference answer**. Each card names the evidence needed to pass. Compare only after recording your own explanation and uncertainty. The **Learning mode** button also provides a short guide to each workspace section. The console preserves raw JSON and source fields when changing languages.

## Exercise index · فهرس التمارين

| # | Exercise | التمرين | Evidence to review |
|---|---|---|---|
| 1 | Sign-in burst | محاولات دخول متقاربة | Five failures on auth-01 and the elapsed time |
| 2 | The next sign-in | الدخول التالي | Three selected failures and one later success |
| 3 | DNS in context | استعلامات DNS ضمن سياقها | Two packet numbers and the directional flow in exercise.pcap |
| 4 | Indicator review | مراجعة مؤشر | Source, confidence and event for 192.0.2.99 |
| 5 | Policy drift | تغيّر السياسة | Host, owner and a missing change authorization |
| 6 | Harmless marker | علامة تدريب آمنة | LabMarker and the distinct CS-008 fixture digest |
| 7 | Verify a copy | التحقق من نسخة | Receipt digest and the new custody action |
| 8 | Missing telemetry | تأخر السجلات | Expected source flag and old heartbeat for archive-01 |
| 9 | One case, two signals | حادثة واحدة وإشارتان | CS-011 grouping and CS-012 chronology on workstation-07 |
| 10 | Brief the reviewer | إحاطة المراجع | Six distinct events, nine links and a proposed next check |
| 11 | An account in EVTX | تعديل حساب في EVTX | Generated account profile, Arabic name, IPv6 and three paired changes |
| 12 | Partial EVTX intake | استيراد EVTX جزئي | Generated partial profile, rejected records 2 and 3 and retry totals |
| 13 | A window across two batches | نافذة زمنية عبر دفعتين | split-a and split-b JSONL files and the 300-second boundary |
| 14 | A nearer sign-in arrives late | وصول متأخر لدخول أقرب زمنياً | late-a and late-b JSONL files, original analyst note and cumulative support |
| 15 | Equal timestamps | تساوي الأوقات | Tied occurrence times and the CS-004 result |
| 16 | The same file twice | استيراد الملف مرتين | Two history rows for [six SSH records](../sample-data/log-ssh.txt) |
| 17 | Recover a format error | معالجة خطأ في الصيغة | Failed EVTX interpretation and a successful JSONL retry |
| 18 | Promote a reviewed subset | إنشاء حادثة من نتائج مراجعة | Saved search and single reviewed event in its case |
| 19 | Analyst priority decision | قرار أولوية المحلل | A changed alert severity and its unchanged source observation |
| 20 | Reports at two times | تقريران في وقتين مختلفين | Two targeted snapshots and a new receipt ID |
| 21 | A reader loses access | سحب وصول قارئ | Case and report visibility in a second browser before and after revocation |
| 22 | Custody handoff | تسليم الحيازة | Two custody heads and one unchanged file digest |
| 23 | Independent signature check | تحقق مستقل من توقيع | Explicit offline trust, key fingerprint and two verification outcomes |
| 24 | Replay coverage | حدود تغطية إعادة الفحص | Selection count, truncation status and stable archive alert ID |
| 25 | Place a retention hold | وضع حجز احتفاظ | Two previews and the held analysis row. Do not execute removal |
| 26 | Restore a private lab | استعادة مختبر خاص | Restored SQLite inventory, audit result and verified receipt |
| 27 | A transfer threshold | عتبة حجم النقل | Port 55000 and a 1,500,000-byte training observation |
| 28 | Reported configuration | الإعدادات المبلّغ عنها | Two supplied answers with different review priorities |
| 29 | Preview a Sigma selection | معاينة اختيار Sigma | [Bundled rule](../sample-data/log-sigma.yml) against a generated preview and a separate SSH file |
| 30 | An inactive observable | مؤشر مستورد غير نشط | STIX source, inactive state and matching event |

## Reproducibility and scope

The linked baseline comprises ten private event excerpts plus a separate intake receipt shared across seven synthetic cases. The later exercises link to those exhibits for comparison and specify their own activity on each card. Nine safe file downloads are constructed in [the course definitions](../backend/training.py). The EVTX exercises generate files via [the synthetic encoder](../scripts/synthetic_evtx.py) from the checkout. They contain no operator logs or real Windows captures.

The generator uses seed 42 and current UTC by default. A fresh run on the same code and runtime can use a fixed UTC anchor to reproduce event bytes. The display window advances with the clock. Clear recent time filters to inspect older examples and compare the exact timestamps in JSON. Use a clean lab for first-import counts and repeatable lifecycle exercises.

```sh
uv run --frozen python - <<'PY'
from datetime import UTC, datetime
from hashlib import sha256
from backend.lab import generate
when = datetime(2026, 12, 12, 12, tzinfo=UTC)
first = generate(when, seed=42)[1]
assert first == generate(when, seed=42)[1]
print(len(first.splitlines()), sha256(first).hexdigest())
PY
```

Run `uv run --frozen python -m pytest -q tests/test_training.py tests/test_professional.py::test_lesson_exhibits` to check the bilingual course structure, upgrade, case and exhibit links, synthetic downloads and selected expected results in disposable SQLite. The [portfolio replay](../scripts/portfolio_check.py) imports and repeats the six-line SSH sample, builds a case and checks its evidence and report. These checks exercise selected workflows. They do not automate every human investigation or assess field detection accuracy.

See [case access](PERMISSION-MATRIX.md), [detection limits](DETECTION-ENGINE.md), [import recovery](RELIABLE-IMPORTS.md) and [private recovery](RESTORE-GUIDE.md) before the advanced exercises.
