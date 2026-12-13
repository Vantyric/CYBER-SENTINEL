# من الصفر إلى تعديل قابل للشرح · ٥٠ تمرين برمجة

هذه التمارين للتطوير في نسخة دراسة مستقلة. ينفذها المتعلّم بنفسه. تفصلها عن [٣٠ حالة تحقيق داخل التطبيق](../TRAINING-LAB.md) حقيقة أن المطلوب هنا شيفرة أو اختبار جديد في كل مرة. استخدم عينات المشروع وحدها. لا تستخدم بيانات تشغيل أو مفاتيح حقيقية، ولا تنفذ تمارين الكتابة على تطبيقك اليومي.

## خطة ثمانية أسابيع

المدة مقترحة. خصص ثلاث جلسات أسبوعية، من ٤٥ إلى ٩٠ دقيقة لكل جلسة. انتقل عندما تستطيع شرح سبب النتيجة وإعادة العمل من نسخة نظيفة. راجع [خريطة الشيفرة](CODE-WALKTHROUGH.md) و[مصفوفة المهارات](SKILLS-MATRIX.md) كل أسبوع.

| الأسبوع | المطلوب أولًا | التمارين | تسليم المتعلّم |
| --- | --- | --- | --- |
| ١ | تعلم أوامر الطرفية والمسارات وGit و`dict` و`list` و`set` وقراءة JSON | E01–E05 | برنامج يراجع سجل العرض ويحسب التقاطع |
| ٢ | اقرأ عن Unicode وUTC و`pytest.mark.parametrize` واستثناءات التحويل | E06–E10 | تغيير صغير للمحلل مع حالات أولوية |
| ٣ | تعلم الترتيب و`deque` ومجموعات المعرّفات وفرق الزمن | E11–E15 | مصفوفة شروط ذات حدود زمنية |
| ٤ | راجع HTTP وFastAPI وحقن الاعتماد ومعنى المعاملة الذرية | E16–E20 | اختبار لمسارين من الاستيراد مع نتائج متوقعة |
| ٥ | تعلم SQL وعمليات الربط والمرشحات والمفاتيح، ثم اقرأ عن البصمات | E21–E30 | مراجعة لقضية وروابطها وإيصالها الاصطناعي |
| ٦ | افهم البايتات والتدفق والبروتوكولات و`Counter` وقيود العينات | E31–E35 | أدوات لتحليل عينات غير متصلة وتفسير الحدود |
| ٧ | تعلم TypeScript وReact و`useEffect` واختبارات Vitest ومبادئ RTL | E36–E45 | تحسين صغير للواجهة واختبار باللغتين |
| ٨ | راجع الاستعادة وقراءة المئينات وإعادة الإنتاج ومراجعة الفرق | E46–E50 | سجل تحقق وعرض تقني من عشرين دقيقة |

## إعداد الدراسة

ابدأ من جذر نسخة تدريب جديدة. تحتاج إلى Git وuv وPython 3.13 وNode.js 24 وnpm. طبّق الإعداد في جلسة طرفية مخصصة للتدريب. في macOS أو Linux تساعد الأوامر التالية على عزل الملفات التشغيلية. لا تشارك مسار البيانات أو نواتج خاصة.

```sh
unset DATABASE_URL SENTINEL_TRUST_DIR
export SENTINEL_DATA="$(mktemp -d)"
test -n "$SENTINEL_DATA" && test -d "$SENTINEL_DATA" || exit 1
uv sync --frozen
(cd frontend && npm ci && npm run build)
uv run --frozen python -m scripts.portfolio_check
uv run --frozen python -m pytest -q tests/test_parsers.py
(cd frontend && npm test)
```

سجل التزام البداية بواسطة `git rev-parse HEAD`. أضف اختباراتك إلى الملف المقترح أو أنشئ ملف `tests/test_practice.py` في نسخة الدراسة. يستخدم [إعداد الاختبار](../../tests/conftest.py) قاعدة مؤقتة. عند تعديل الواجهة ضع اختبارات Vitest في `frontend/src`. قبل كل تعديل توقّع النتيجة، ونفذ الاختبار، ثم غيّر أقل قدر من الكود وقارن النتيجة. لا تغيّر حالات القبول القديمة لتسهيل النجاح.

## أ · قراءة الملفات والدليل العددي

[سجل العرض](../../benchmarks/stable/portfolio.json) · [العينة](../../sample-data/log-ssh.txt) · [برنامج العرض](../../scripts/portfolio_check.py)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E01 | اقرأ سجل العرض عبر `Path.read_text` و`json.loads` واكتب دالة تلخص التمرين الأول والتكرار. | تُرجع 6 مقبولة ثم صفرًا، وصفر مكررات ثم 6. تفصل `training` عن `first_batch`. |
| E02 | اكتب دالة تستخدم `set` لحساب اتحاد وتقاطع قوائم `supporting_events`. | يساوي التقاطع 3 والاتحاد 6 ويطابق `case_event_ids` دون افتراض أول معرّف. |
| E03 | احسب بصمة العينة من `read_bytes` باستخدام `hashlib.sha256` وقارنها بالحقل الموثق. | يتطابق `hexdigest` مع `source_and_report_sha256`. تشرح لماذا يجب قراءة البايتات كما هي. |
| E04 | استخرج التوقيت الأول والأخير من الأسطر إلى `datetime`، واحسب المدة بعد الفرز. | تبقى المدة 49 ثانية بعد عكس ترتيب الأسطر في الذاكرة. |
| E05 | أضف دالة تدقيق إلى نسخة برنامج العرض تقارن عدد الروابط بعدد الملاحظات الفريدة. | ينجح مثال 9 روابط و6 أحداث، وتلتقط الدالة حذف رابط من نسخة مصطنعة من قائمة القضية. |

## ب · الشكل الموحد للبيانات

[المحلل](../../backend/parsers.py) · [اختبارات الصيغ](../../tests/test_parsers.py) · [اختبارات المزود](../../tests/test_input_profiles.py)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E06 | اكتب اختبارًا يستدعي `parse` لملف SSH ويراجع `Counter` حسب نوع الحدث. | يحتوي العد على 5 من `login_failed` وواحد من `login_success` مع صفر أخطاء. |
| E07 | أضف حالة معلّمة بوقت واحد معبر عنه بإزاحتين مختلفتين في JSONL. | يتساوى `timestamp` المطبّع للمدخلين. لا تفترض تساوي بصمة سجلين يختلف تمثيلهما الأصلي. |
| E08 | اكتب اختبارًا لسجل يحوي `host` و`hostname` وقيمة فارغة في حالة ثانية. | يأخذ `pick` الحقل الأول الصالح ثم يستعمل البديل عند فراغه. |
| E09 | أضف في نسخة التدريب اسمًا بديلًا `lab_device` في نهاية قائمة أسماء المضيف في `_record`. | يُستعمل إذا خلا الإدخال من الأسماء الموجودة. يبقى `host` أولى عند اجتماعهما، وتظل القيمة الافتراضية `unknown`. |
| E10 | اصنع ملف JSONL في الذاكرة بسطرين صالحين مختلفين وسطر أوسط ناقص، ثم عدّل الاختبار لمقارنة أرقام الأخطاء. | يبقى سجلان ويشير الخطأ للسطر 2. لا يطبع الاختبار محتوى السطر الناقص. |

## ج · القرارات الزمنية والقواعد

[المحرك](../../backend/engine.py) · [اختبارات القواعد](../../tests/test_engine.py) · [إعادة الفحص](../../tests/test_late_events.py)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E11 | اكتب اختبارًا يعكس ترتيب أحداث العينة بعد تثبيت معرّفاتها ويقارن أزواج `rule_id` و`event_ids`. | تعطي النسختان المجموعة نفسها عند تثبيت ساعة التقييم والقواعد. |
| E12 | وسّع حالات CS-001 بعينتين اصطناعيتين يمتد كل منهما على 300 و301 ثانية على الترتيب. | تتأهل الأولى وحدها عند تثبيت بقية الخصائص ووجود خمسة أحداث في كل عينة. |
| E13 | استخدم `evt` و`match` لاختبار CS-005 مع مضيف متوقع له حدث عمره 3600 ثم 3601 ثانية، واضبط `expected_hosts` في استدعاء `detect` عند الحاجة. | يظهر تأخر السجلات في الثانية، ولا يظهر في عينة بلا ملاحظة سابقة. |
| E14 | أضف اختبارًا يظهر فرق الزمن المتساوي والزمن الأسبق بين تسجيل الدخول وتعديل الحساب في CS-012. | تفشل المطابقة عند التعادل وتنجح بفارق ثانية واحدة للمضيف والحساب نفسيهما. افصل نتيجة CS-004. |
| E15 | اكتب دالة تلخص `event_ids` و`matched_event_ids` في حالة الدعم المتأخر ضمن اختبار إعادة الفحص. | يظهر عدد الدعم التراكمي وآخر نافذة منفصلين ولا يُحسب المعرّف ذاته مرتين. تظل ملاحظة المحلل محفوظة. |

## د · API ودورة الاستيراد

[مدير المهام](../../backend/jobs.py) · [خط المعالجة](../../backend/pipeline.py) · [اختبار الاستيراد](../../tests/test_import_jobs.py) · [اختبار API](../../tests/test_api.py)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E16 | استخدم `api` في pytest لرفع عينة SSH على المسار المتزامن مرتين، ثم اقرأ سجل المحاولات. | تختلف معرفات المحاولات ويبقى عدد أحداث المضيف 6 ويكون عدد مكررات الثانية 6. |
| E17 | ابنِ ملفًا محليًا من 31 سطرًا غير صالح مع سجل JSONL واحد صالح ومرره إلى `pipeline.ingest` داخل اختبار. | يساوي عدد المرفوض 31 ويبلغ طول قائمة التفاصيل 30 والمقبول 1. |
| E18 | عدّل اختبارًا جديدًا ليقارن النتيجة النهائية للمهمة الخلفية مع نتيجة مسار HTTP المتزامن في مختبرين مستقلين. | تتطابق أعداد المقبول والمرفوض والتنبيهات وتختلف آلية وصول النتيجة. لا تقارن الزمن أو المعرّفات مباشرة. |
| E19 | أضف دالة تلخص الحالات النهائية من صفحات المحاولات المأخوذة من بيانات مصطنعة. | تفرز `completed` و`partial` و`failed` و`cancelled` بصورة مستقلة وتستبعد الأعمال الجارية من مقام معدل الاكتمال. |
| E20 | وسّع اختبار الإلغاء القائم لتكرار فحص النتائج بعد إعادة فتح مساحة الاختبار المؤقتة. | تظل المحاولة الملغاة بلا أحداث جزئية، وتبقى أول دفعة ناجحة مستقلة كما كانت. استخدم إشارات الاختبار بدل تأخير ثابت. |

## هـ · SQL والبحث والقضية

[دوال البحث](../../backend/search.py) · [عمليات القضية](../../backend/operations.py) · [حساب الإجمالي](../../tests/test_search_totals.py) · [اختبارات التحقيق](../../tests/test_professional.py)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E21 | أضف حالة لقائمة من خمسة صفوف مطابقة بحجم صفحتين من عنصرين ثم صفحة ثالثة. | ترجع الصفحة الثالثة عنصرًا واحدًا وإجمالي 5 بقراءة واحدة وفق عدّ الاختبار. |
| E22 | اكتب اختبارًا لفترتين متجاورتين في `search` مع حدث عند الحد الفاصل. | يظهر الحدث في الفترة الثانية فقط. يساوي مجموع عددي الفترتين عدد الفترة المجمعة. |
| E23 | أنشئ استعلام SQLAlchemy على `Link` يحسب الصفوف و`distinct(event_id)` للتنبيهين في العرض. | تحصل على 9 و6 بعد تقييد النطاق بالتنبيهين وتطابق النتيجة حساب E02. |
| E24 | أضف اختبارًا يرقّي اختيار حدث واحد من بحث محفوظ يضم أكثر من نتيجة. | تحتفظ القضية بمعايير البحث وتحتوي على المعرّف المختار فقط. يبقى البحث متاحًا. |
| E25 | أضف اختبارًا يغيّر نافذة البحث بعد إنشاء القضية من اختيار موثّق، باستخدام الحقول القابلة للتعديل. | تبقى معايير `criteria` المحفوظة وقت الترقية دون تغيير. يعكس البحث اللاحق التعديل الجديد. |

## و · النسخ والإيصالات والتقارير

[الإيصال](../../backend/operations.py) · [التحقق المستقل](../../scripts/verify_evidence.py) · [تغيّر المصادر](../../tests/test_replay_scope.py) · [التصدير](../../backend/search.py)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E26 | اكتب ملخصًا لبيانات `manifest` المصطنعة يطبع الحجم وعدد خطوات الحيازة فقط. | يتساوى عدد الخطوات مع طول `custody` ولا تظهر في الخرج أسماء المشغّلين أو المحتوى. |
| E27 | استدعِ `verify` المستقلة في اختبار مرة بإيصال المختبر فقط ومرة معه ملف العينة. | يفيد `chain_valid` باتساق السلسلة في الحالتين، ويتغير `file_checked` من خطأ إلى صواب. |
| E28 | أضف اختبارًا يستخرج رأسي الحيازة قبل تسجيل تحقق جديد وبعده من عينة مؤقتة. | يختلف الرأسان وتتطابق بصمة الملف وتزداد السلسلة بمقدار واحد. |
| E29 | اكتب مقارنة بين تقريري قضية اصطناعية يفصل بينهما ضم دليل آخر. | تظل اللقطة الأولى ثابتة، وتضيف الثانية معرّف الدليل الجديد فقط إلى قائمة الأدلة السابقة. |
| E30 | أضف اختبارًا على `clean` يتعامل مع مستويات متداخلة في وثيقة مؤلفة من قوائم وقواميس اصطناعية. | تحذف الحقول المستبعدة في كل مستوى مع بقاء حقل عنوان عربي ودون تغيير الكائن الأصلي. |

## ز · التحليل غير المتصل

[ملفات وحزم](../../backend/analysis.py) · [القيم المرجعية](../../backend/intelligence.py) · [اختبارات التحليل](../../tests/test_analysis.py) · [اختبارات STIX](../../tests/test_pro_analysis.py)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E31 | اكتب دالة تقارن `static` على 4096 بايتًا متساوية وأخرى من `bytes(range(256)) * 16` بقائمة قواعد فارغة. | تحصل على إنتروبيا 0 ثم 8 وكتلة كاملة واحدة في كل حالة. اترك الحكم على الملف خارج دالة الحساب. |
| E32 | احسب عدد الكتل الكاملة والمتبقي باستخدام `divmod` لعينة مولّدة من 8193 بايتًا وقارنها ببيانات `metadata`. | النتيجة كتلتان مستقلتان وبايت زائد. لا يُحتسب البايت كتلة كاملة. |
| E33 | حلّل `demo_pcap()` واكتب تأكيدًا يجمع أحجام الحزم المعروضة ويقارنها بالإجمالي في العينة الصغيرة. | توجد ست حزم، ومجموع أحجامها يساوي `captured_bytes`. تتوقف المقارنة المباشرة عند اقتطاع معاينة الحزم. |
| E34 | صمّم ملخصًا لدالة `pcap` يعيد معدل البايتات مع وحدة القياس، وأضف مثالًا لحزمة واحدة من أدوات الاختبار. | تُعرض قيمة غير متاحة عند مدة صفر، ويُطابق المثال متعدد الأزمنة قسمة الحجم على المدة بدقة ثلاثة منازل. |
| E35 | مرّر عنوان IP مخصصًا للتوثيق مثل `192.0.2.5` ونطاق `example.org` إلى `stix_bundle` مرتين وقارن المخرجات. | يتطابق معرّف كل كائن بين المرتين وتختلف هوية الحزمة. لا تخرج بيانات ملاحظات الموظف المصطنعة. |

## ح · TypeScript ومعالجة حالات الواجهة

[المساعدات](../../frontend/src/lib.ts) · [المراقبة](../../frontend/src/importer.ts) · [الترجمة](../../frontend/src/importMessages.ts) · [اختبارات المراقبة](../../frontend/src/importer.test.ts)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E36 | اختبر `query` بإدخال عربي يحتوي على `&` و`+` وقيمة اختيارية فارغة. فك الترميز عبر `URLSearchParams`. | تعود عبارة البحث الأصلية دون انقسام ويحذف المفتاح الفارغ. |
| E37 | وسّع اختبارات `fmt` بدالة جدولية تغطي الصفر والقيمة المنطقية الكاذبة والقائمة الفارغة والنص الفارغ. | يُحفظ معنى الصفر و`false`، وتظهر شرطة الغياب في الحالتين الفارغتين. |
| E38 | اكتب اختبارًا يمرر `importMessage` تشخيصًا مرقمًا في اللغتين، ثم رسالة مصطنعة غير معروفة. | يبقى رقم السطر حاضرًا في الترجمة ولا تتغير الرسالة المجهولة. يحتفظ الاختبار بالقيمة الأصلية. |
| E39 | وسّع اختبارات `importFinished` لتغطية الحالات الثلاث قيد العمل والأربع النهائية. | لا يُحسب `cancelling` ضمن الأعمال المنتهية. ينتج `true` لأربع حالات فقط من السبع. |
| E40 | استعمل مؤقتات Vitest الوهمية لمحاكاة انقطاعين في `watchImport` ثم استجابة سليمة وحالة نهائية. | يتدرج الانتظار إلى ثانية ثم ثانيتين، ويعود بعد النجاح إلى نصف ثانية، ويتوقف بعد النتيجة النهائية. أعد المؤقتات الطبيعية عند التنظيف. |

## ط · تدريب ثنائي اللغة وإتاحة الاستخدام

[إنشاء الدروس](../../backend/training.py) · [فحوص البطاقات](../../tests/test_training.py) · [عرض الدروس](../../frontend/src/views.tsx) · [اختبارات React](../../frontend/src/records.test.tsx)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E41 | اكتب أداة تقارن حقول `LESSONS` بترجماتها في `ar`، وتطبع أرقام البطاقات ذات عناصر التعلم الناقصة. | تراجع 30 بطاقة وسؤالين وجوابين في كل لغة. اختبر الأداة على نسخة في الذاكرة حُذف منها عنصر واحد. |
| E42 | اجمع أرقام `exhibit` عبر `Counter` واربطها برقم كل درس، ثم أنشئ فهرسًا بالعربية. | تستعمل الدروس 10 مجموعات معروضات وتظهر أرقام الدروس الثلاثين مرة واحدة في الفهرس. |
| E43 | أضف اختبارًا إلى `filterLessons` باستخدام 26 بطاقة اصطناعية وعبارات عربية بالتطويل والحركات. | يتساوى عدد النتائج لعبارة مضبوطة وصورتها البسيطة. تعيد الصفحة الثانية بطاقة واحدة إذا تطابقت البطاقات كلها. |
| E44 | في نسخة التدريب أضف وصفًا مختصرًا باللغتين لحالة القائمة الخالية عند تصفية الدروس، واكتب اختبار إظهار منفصلًا. | تظهر رسالة مفهومة عند صفر نتائج، وتختفي بعد مسح المرشح. لا تستبدل تنبيه خطأ الشبكة برسالة فراغ. |
| E45 | أضف سيناريو Playwright إلى [اختبارات المتصفح](../../frontend/e2e/console.spec.ts) لتجربة فتح مربع البحث بلوحة المفاتيح ثم إغلاقه في اتجاهَي الكتابة. | يفتح الحوار ويُقرأ عنوانه ويعود التركيز إلى عنصر الاستدعاء عند إغلاقه. سجّل نتيجة متصفح الاختبار وحدها، وافصل فحص قارئ الشاشة. |

## ي · الاستعادة والقياس والمشروع الختامي

[استرجاع القاعدة](../../tests/test_recovery_pro.py) · [النسخ مع مهام معلقة](../../tests/test_pending_backup.py) · [القياس](../../scripts/benchmark_pro.py) · [إيصال العرض](../../scripts/portfolio_check.py)

| الرمز | المهمة البرمجية | معيار قبول التمرين |
| --- | --- | --- |
| E46 | وسّع اختبار الاستعادة المحلية ليقارن جرد معرّفات الأدلة وروابط القضية قبل النسخ وبعد الاستعادة إلى هدف مؤقت جديد. | يتطابق جرد البيانات المطلوبة دون نقل الجلسات. تنتهي التجربة في بيئة الاختبار التي أنشأتها. |
| E47 | اكتب اختبارًا معلّمًا للحالات السبع باستخدام `reject_pending_imports` مع صفوف مصطنعة تحمل `background=True`. | ترفض الدالة الحالات المعلقة الثلاث وتسمح بالأربع النهائية. أضف سجلًا متزامنًا قديمًا لتوضيح اختلاف حكمه. |
| E48 | نفّذ دالة مئين بالرتبة الأقرب العليا وقارنها مع `summary` على المئة عدد من 1 إلى 100 بعد خلطها ببذرة ثابتة. | تعود القيم 50 و95 و99 للمئينات المقابلة. يبقى ترتيب العيّنات المدخلة محفوظًا في السجل الخام. |
| E49 | اكتب قارئًا لناتج حمل صغير من [benchmark](../../scripts/benchmark.py) يحسب معدل الاستيراد من حجم التجربة وزمن الجدار في `totals.wall_ms`. | يطابق المعدل `ingest_eps` بعد التقريب إلى منزلة واحدة. يرفض القارئ مدة صفر ولا يخلط زمن CPU بزمن الجدار. |
| E50 | أعد تنظيم نسخة تدريبية من `portfolio_check.exercise` لتخرج ملخصًا عربيًا وعدديًا للدفعة وإعادتها والقضية والإيصال، وأضف اختبار انحدار للملخص. | تتطابق القيم مع E01–E05 وتظل نتيجة JSON الأصلية قابلة للقراءة. اعرض التعديل وحدوده ونتيجة اختباره من دون بيانات خاصة. |

## نموذج بداية للتمرين E02

```python
import json
from pathlib import Path

record = json.loads(Path("benchmarks/stable/portfolio.json").read_text())
support = record["supporting_events"]
a, b = set(support["CS-001"]), set(support["CS-002"])
assert len(a & b) == 3
assert len(a | b) == 6
assert (a | b) == set(record["case_event_ids"])
```

## فحص نهاية كل أسبوع

اختر الاختبار الموافق من [المصفوفة](SKILLS-MATRIX.md)، ثم شغّل الفحوص العامة في نسخة الدراسة. راجع الفروق وأسباب أي اختبار متجاوز على حدة. اختبارات المتصفح تحتاج خدمة اختبار معزولة. راجع [إعداد التشغيل](../../frontend/playwright.config.ts) و[مثال بيئة التكامل](../../.github/workflows/ci.yml). لا تشغّلها على المنفذ الافتراضي دون التأكد من وجهتها.

```sh
uv run --frozen ruff check backend scripts tests migrations
uv run --frozen python -m pytest -q
(cd frontend && npm run lint && npm test && npm run build)
git diff --check
```

لـ E49 يمكنك تشغيل `uv run --frozen python -m scripts.benchmark --http --sizes 1000` في بيئة الدراسة فقط. قارن الزمن داخل التجربة نفسها. لا تعدّ تقديرات زمن الدراسة أو معايير القبول نتائج اختبارات منفذة. قبل استخدام صياغة [السيرة الذاتية](CV-DESCRIPTION.md)، أعد [العرض](DEMO-WALKTHROUGH.md) وحدد تجربة واحدة أجريتها بنفسك.

<!-- english -->

## Practical study plan

Work in a disposable clone and a dedicated synthetic database. Read the [project overview](PROJECT-OVERVIEW.md), install the locked dependencies and run the [interview demonstration](DEMO-WALKTHROUGH.md). Keep a local journal of predictions, changes, failed checks and measured outcomes. Never commit real incident data or account files.

### Session 1 · Reconstruct the sample case

Run `uv run --frozen python -m scripts.portfolio_check`. Sketch the six events on paper. Mark the three shared IDs in the overlap of the two findings. Trace the identities from the imported file through [the pipeline](../../backend/pipeline.py) to the incident report. Explain why a repeated file produces zero new rows.

**Check your understanding.** Close the code and name the occurrence, ingestion and alert creation clocks. Explain why an old log can create a current alert.

### Session 2 · Extend a parser

In [the parser tests](../../tests/test_parsers.py), add a JSON Lines example containing a synthetic vendor alias such as `lab_device`. Require it to populate the host only when the existing host field is absent. Include a second row with both fields and a third malformed line.

Run `uv run --frozen python -m pytest tests/test_parsers.py` and inspect the expected failure. Make the smallest change to the host field selection in [parsers._record](../../backend/parsers.py). Rerun the test suite. Then design a separate format for a fictional training export. Give it an explicit format name, fixture, field mapping, size limit and UI selector. Document unsupported shapes.

**Acceptance.** The first row uses the alias, the second keeps the canonical host and the third increments the rejected count. Existing formats and redaction tests still pass.

### Session 3 · Author and test a detection

Read [the sample Sigma rule](../../sample-data/log-sigma.yml). Duplicate it locally with a new title and restrict the username to `trainee`. Validate with `uv run --frozen cyber-sentinel rule path/to/your-rule.yml`. Replace the path with your local filename. Use the preview in Detection rules before saving. The generator uses `lab-user`, so a trainee-only preview can correctly show zero.

Write a Python test using [test_fixture_to_alert_and_replay](../../tests/test_engine.py) as a guide. Compare the six-line SSH sample with an otherwise identical batch under a different synthetic account. Change one failure into a success and predict which rules still apply.

**Acceptance.** Explain five custom matches on the untouched fixture, zero custom matches for the other account and the separate behavior of each built-in rule. Repeat with reversed input order.

### Session 4 · Investigate and challenge a conclusion

Follow the [network exercise](../NETWORK-ANALYSIS.md). Compare the flow counts with the packet rows. Next open receipt.txt in the [forensics exercise](../DIGITAL-FORENSICS.md). Verify and document custody, then inspect the isolated tamper test in [the API suite](../../tests/test_api.py). Never modify an original evidence file.

**Acceptance.** Write a three-sentence handoff containing one verified observation, one plausible alternative explanation and one next action. Name a claim that the capture alone cannot support.

### Session 5 · Check access and presentation

Read the [case policy](../PERMISSION-MATRIX.md) and compare its visible controls with [auth.py](../../backend/auth.py). Add a component test for the read-only presentation of a synthetic record. Change a label in English and Arabic, then run the frontend checks. Verify both directions at mobile width and repeat the main interaction with a keyboard.

```sh
uv run --frozen python -m pytest tests/test_api.py
cd frontend
npm run lint
npm test
npm run build
```

**Acceptance.** Show the read-only and editable states in a component test. Explain why hiding a control alone cannot protect the data.

### Session 6 · Measure and present

Read [the benchmark protocol](../PERFORMANCE-BENCHMARK.md). Run the 1,000-row version with `uv run --frozen python -m scripts.benchmark --http --sizes 1000`. Compare the indexed host query, broad text scan and in-process HTTP timings. Change one workload factor at a time.

**Acceptance.** Give the [seven-minute demo](DEMO-WALKTHROUGH.md) without reading the reference answers. Describe one change you personally tested, its limitations and one unanswered question. Only then adapt [the CV wording](CV-DESCRIPTION.md) to reflect your own work.

### Modification lab

1. On a practice branch change only the synthetic generator to emit four failed Windows sign-ins and a success. Predict which of CS-001 and CS-002 will still fire. Add an assertion to a copy of the EVTX test and run `uv run --frozen python -m pytest tests/test_evtx.py`. Explain the evidence IDs and the role of the threshold.
2. In a private temporary lab import the SSH fixture under the wrong format, retry it as SSH, then compare the attempt digest, counts and links. In a test change a byte and assert the retry gets 409. Consult [the regression suite](../../tests/test_professional.py).
3. Export an exercise receipt and preserve its checksum separately. Modify a copy of the receipt's owner and run the standalone verifier against that copy. Explain why an independent checksum matters if someone can rewrite both a record and its hash.
4. Extend a teaching hint in both languages in [learn.tsx](../../frontend/src/learn.tsx). Test narrow RTL and wide LTR navigation, then run the frontend lint, unit and build commands. Keep a before and after screenshot without credentials.
