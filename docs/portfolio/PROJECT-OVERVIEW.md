# مشروع CYBER SENTINEL في خمس دقائق قراءة

**صاحب المشروع هو Vantyric.** تم التنفيذ والتوثيق والاختبار بمساعدة Codex وأدوات الذكاء الاصطناعي. تصف هذه المحفظة ما يفعله البرنامج. عند تقديمه اذكر ما نفذته وجربته بنفسك، وافصل ذلك عن مساهمة الأدوات.

## الفكرة في مثال واحد

كيف تشرح سبب ظهور تنبيه لشخص آخر؟ افتح [ستة أسطر مصطنعة](../../sample-data/log-ssh.txt). تظهر خمس محاولات دخول غير ناجحة ثم دخول ناجح. يسجل البرنامج تنبيهًا لتقارب المحاولات وآخر للتتابع. لو أضفت التنبيهين إلى قضية، ستجد تسع إشارات إلى أحداث، لكن ثلاثة أحداث مشتركة بينهما. ستة أحداث مميزة إذن. اسأل صاحب الحساب عن السياق قبل استنتاج السبب.

- **الحدث** ملاحظة مؤرخة من مصدر. **التنبيه** نتيجة شرط يذكر الأحداث التي استند إليها. **القضية** تجمع ما اختاره المحلل وقراراته ومهامه.
- **الدليل** نسخة تخص قضية وتملك بصمات وسجل حيازة. تحميل ملف كسجل للأحداث وحده لا ينشئ دليلًا في الخزنة. **التقرير** لقطة وقت الإنشاء يمكن مقارنتها بما استجد.
- **المختبر** يتيح [٣٠ تمرين تحقيق](../TRAINING-LAB.md). أما [تمارين البرمجة الخمسون](LEARNING-GUIDE.md) فمخصصة لفهم الشيفرة وتعديلها في نسخة تدريب مستقلة.

## أول تجربة

حضّر الأدوات وفق [دليل التشغيل](../../README.ar.md). داخل جذر نسخة دراسة مستقلة شغّل الأمر الآتي. ينشئ الاختبار قاعدة SQLite مؤقتة وحسابًا اصطناعيًا ويتصل بالتطبيق داخل عملية الاختبار.

```sh
uv run --frozen python -m scripts.portfolio_check
```

قارن `first_batch.accepted` و`replay.duplicates` و`case_event_ids` مع [سجل النسخة المستقرة](../../benchmarks/stable/portfolio.json). ابحث عن 6، ثم 6، ثم ستة معرّفات فريدة تتطابق مع اتحاد المجموعتين. افحص `verified` و`report_training`. تتغيّر الأرقام التسلسلية والأزمنة بين البيئات. يختبر هذا البرنامج مسار HTTP المتزامن. استخدم [العرض المرئي](DEMO-WALKTHROUGH.md) لمشاهدة المسار الخلفي.

## اختر مسارك

| غرضك | ابدأ هنا | النتيجة التي تعرضها |
| --- | --- | --- |
| أفهم التصميم | [المكونات ومخططات التدفق والعلاقات](CODE-WALKTHROUGH.md) ثم [القرارات والمفاضلات](ENGINEERING-CHALLENGES.md) | تتبع ملفًا من الطلب إلى صفوف الربط والتقرير |
| أتعلم بالتجربة | [خطة الدراسة والتمارين](LEARNING-GUIDE.md) ثم [مصفوفة المهارات](SKILLS-MATRIX.md) | تعديل صغير مع توقع واختبار ونتيجة موثقة |
| أستعد لمقابلة | [أسئلة مع الأجوبة](INTERVIEW-GUIDE.md) و[عروض ٣ و٧ و٢٠ دقيقة](DEMO-WALKTHROUGH.md) | فسّر النتيجة واذكر قدرًا من عدم اليقين |
| أكتب السيرة الذاتية | [صياغة عربية وإنجليزية](CV-DESCRIPTION.md) | صِف المشروع واذكر بدقة حدود مساهمتك |

## الحدود التي تهم المراجع

المشروع مختبر دفاعي محلي في مساحة عمل واحدة. يمكن تقييد القضايا، وتظل الأحداث الأساسية مشتركة داخل المساحة. يعمل على عينات وسجلات مستوردة. لا يجمع حركة حية، ولا يثبت تطابق قاعدة أو بصمة سبب النشاط أو أصالة المصدر. تحقق من [حدود الدعم](../KNOWN-LIMITATIONS.md) و[سجل الاختبارات](../TEST-RESULTS.md) قبل وصف أي بيئة تشغيل.

<!-- english -->

## Cyber Sentinel | Project overview

**Owner and tools.** Vantyric defined the local teaching goal, selected the scope and accepted the license and release criteria. Codex and its parallel coding agents implemented changes, prepared documentation and ran the automated checks. Claim only personal work you performed. Demonstrate a grant and revocation, a verified external checkpoint and one training exercise. Explain [tested limits](../KNOWN-LIMITATIONS.md) and [performance results](../PERFORMANCE-BENCHMARK.md).

**Can a second analyst reconstruct why a sign-in was flagged?** This portfolio project follows a small piece of evidence from a local log file to a case report. It provides a bilingual workbench for SOC trainees, incident responders and interviewers who want to inspect the reasoning behind a finding.

### What to show

Import the [synthetic SSH fixture](../../sample-data/log-ssh.txt). Five failed attempts precede a success. One rule looks for the failure threshold and another examines the following sign-in. They overlap, so adding both to a case should yield six distinct events. A reviewer can inspect the conditions, identify shared evidence and compare the stored digest against the source.

The [recorded synchronous API run](../../benchmarks/stable/portfolio.json) shows the result on one temporary SQLite database. Reproduce it with `uv run --frozen python -m scripts.portfolio_check`. The [seven-minute demonstration](DEMO-WALKTHROUGH.md) covers the same investigation through the console using background imports.

### How the pieces fit

- **Investigation interface.** React, TypeScript and a Vite build provide English and Arabic navigation, dashboards, saved hunts, case details and local report exports.
- **Processing.** FastAPI routes validate sessions and apply role checks. Python parsers normalize selected exports, an in-process detector records reasons and event references, and SQLAlchemy persists the related rows.
- **Analysis.** Scapy decodes offline headers. Restricted YARA runs in a separate process. Evidence verification compares a stored copy against intake data. The training lab creates its own examples.
- **Engineering review.** Alembic migrations, Python tests, Vitest, Playwright scripts and repeatable benchmarks are available for inspection. Consult [test results](../TEST-RESULTS.md) for the platforms actually exercised.

### Honest scope

This is a single-workspace learning project developed with Codex assistance. It does not represent professional SOC employment, an independent audit or proof of proficiency. Detection rules express hypotheses. A stored hash cannot establish acquisition history, and an analyst must still decide what the observations mean. See [the skills matrix](SKILLS-MATRIX.md) for practice tasks and [the design references](../COMPETITIVE-ANALYSIS.md) for comparison with established projects.
