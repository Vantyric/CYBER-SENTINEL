# دليل المقابلة التقنية · ١٠٠ سؤال وجواب

اختَر سؤالًا من كل محور. أخفِ عمود الإجابة أولًا، ثم افتح الدالة أو الاختبار المذكور في مقدمة المحور. قدّم مثالًا من تجربة فعلية وحدّد ما يمكن استنتاجه منها. اذكر أنك صاحب المشروع وأن التنفيذ تم بمساعدة Codex وأدوات الذكاء الاصطناعي. هذه إجابات عن البرنامج، ولا تمثل خبرة توظيف أو نتيجة امتحان.

## ١ · بنية التطبيق وعقود الخدمة

[دورة الحياة](../../backend/main.py) · [النماذج](../../backend/db.py) · [التشغيل](../../backend/cli.py) · [اختبارات API](../../tests/test_api.py)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q001 | ما الذي يجعل المنصة تطبيقًا واحدًا متعدد الوحدات؟ | يشغّل `serve` تطبيق FastAPI واحدًا. يفصل التحليل والبحث والكتابة إلى وحدات تستعمل نماذج SQLAlchemy نفسها، فتجتمع التغييرات المرتبطة داخل معاملة واحدة. |
| Q002 | كيف تبدأ رحلة طلب في واجهة المستخدم؟ | يقرأ `route` اسم الصفحة والمعايير من الجزء بعد علامة الرقم. يختار React المشهد، وتضيف دوال الطلب البادئة `/api/v1/`. عنوان الصفحة وحده لا يحدد ما سيعيده الخادم. |
| Q003 | ماذا يجهز `lifespan` قبل استقبال الحركة؟ | يطبق الترحيلات، وينشئ قفل الكاتب ومدير المهام، ويهيئ القواعد ويستعيد المحاولات، ثم يبدأ المستهلك بعد تثبيت حالة الاستعادة. |
| Q004 | لماذا يتعامل التطبيق مع الكتابات بالتتابع؟ | تتشارك عمليات مثل إلحاق روابط القضية وتحديث سجل التدقيق حالة سابقة. يقلل التسلسل تعارضها، ويدفع الكاتب التالي ثمن الانتظار خلال دفعة طويلة. |
| Q005 | هل زيادة عدد عمليات الخدمة تكفي لرفع الإنتاجية؟ | لكل عملية قفلها وطابورها المحليان. يلزم تنسيق مشترك وقياس للتنافس قبل تعديل نموذج العملية الواحدة، حتى مع PostgreSQL. |
| Q006 | ما الذي يقدمه `db.session` لمعالج الطلب؟ | يتيح جلسة SQLAlchemy للمعالج ثم يثبت المعاملة عند نجاحها. يتراجع عند الاستثناء ويفحص مراجع نسخ الأدلة المعلقة قبل أي تنظيف. |
| Q007 | ما فائدة `flush` عندما سيحدث `commit` لاحقًا؟ | تُرسَل التغييرات إلى قاعدة البيانات داخل المعاملة للحصول على معرّفات، مثل معرّف المصدر قبل ربط الأحداث. يبقى التراجع ممكنًا إلى حين التثبيت. |
| Q008 | لماذا يجمع `Event` أعمدة ثابتة مع `data`؟ | تخدم حقول الوقت والمضيف والمصدر الاستعلامات المفهرسة، وتستوعب الوثيقة حقول كل منتج. يعتمد المخزن JSONB في PostgreSQL وJSON في SQLite. |
| Q009 | ماذا تغيّر بين الترحيلين 002 و003؟ | أضاف الأول فهرسًا إلى `events.batch`. أنشأ الثاني `attempts` بمعرّف المستخدم ورمز فريد لتسجيل الرفع المتكرر بصورة مستقلة. |
| Q010 | كيف تقارن عقد HTTP بما يفعله الكود؟ | أبدأ بملف [OpenAPI](../openapi.json) ثم أقارن نوع الحقول والمسار بمعالج `main.py` وبالاختبار. أعود إلى `operations.fields` للأجسام الديناميكية التي يقبلها المعالج كقاموس. |

## ٢ · القراءة والتطبيع وهوية السجل

[parse و_record](../../backend/parsers.py) · [قارئ EVTX](../../backend/evtx.py) · [الصيغ](../../tests/test_parsers.py) · [حالات المزود](../../tests/test_input_profiles.py)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q011 | لماذا تختلف أعداد المصدر والمحاولات والأحداث؟ | يعرّف `Source` محتوى الملف بالبصمة، ويسجل `Attempt` نشاط الرفع، ويمثل كل `Event` ملاحظة مميزة. قد يرفَع الملف مرتين وتبقى دفعة الملاحظات واحدة. |
| Q012 | ما الفرق بين `event_id` و`id`؟ | قد يرد الأول من المصدر مثل `EventRecordID`. تعيّن قاعدة البيانات الثاني وتستعمله روابط التنبيهات والقضايا. قد لا يتضمن المصدر أي معرّف. |
| Q013 | كيف يحدّد `parse` الصيغة تلقائيًا؟ | يفحص ترويسة EVTX أو بدايات مثل JSON وحقول CSV المعروفة وتعليقات Zeek، ثم يحاول قواعد السطر عند الاقتضاء. يُفضَّل تحديد الصيغة المعروفة عند الالتباس. |
| Q014 | ما حدود دفعة السجلات؟ | تفرض الثوابت 10 MiB للملف و20 ألف سجل و64 KiB للسجل. تجاوز حد الدفعة قد يرفض العملية، أما خلل سطر مستقل فيمكن عدّه مع الاحتفاظ بالجيران السليمين. |
| Q015 | لماذا قد يتحول سجل مكتوب بعد منتصف الليل إلى تاريخ سابق؟ | يحفظ `_iso` الوقت بتوقيت UTC. يقع أول يوم محلي ضمن اليوم السابق بتوقيت UTC أحيانًا. تُفسَّر الطوابع من دون منطقة وفق افتراضات `_time`. |
| Q016 | كيف يتعامل محلل Syslog مع غياب السنة؟ | ينطلق من السنة الحالية في UTC. إذا وقع التاريخ بعد أكثر من يوم في المستقبل يرجع سنة. تؤثر هذه القرينة على قراءة الأرشيفات القديمة. |
| Q017 | لماذا يُراجع اسم مزود Windows وقناته؟ | قد يتكرر رقم الحدث بين منتجين. يشترط تعيين أرقام Windows المعروفة توافق معلومات المزود والقناة عندما تكون متاحة، ويحتفظ بدعم سجلات أقدم تفتقدهما. |
| Q018 | ماذا يحدث لعنوان IPv4 الممثل داخل IPv6؟ | تستخدم `canonical_ip` الخاصية `ipv4_mapped` لتوحيد العنوان بصيغة IPv4. تستعملها دالة `_record` والمرشحات الدقيقة للأحداث وإعداد المؤشر، فيتطابق التمثيل في هذه المسارات. |
| Q019 | هل `raw_event` نسخة مطابقة للبايتات المستلمة؟ | يمر السجل المفكوك على `_clean` التي تنقح حقولًا محددة، وقد تتغير تمثيلات النص. يحتفظ المشغّل بالأصل المصرح به منفصلًا عند الحاجة لإثبات تطابق البايتات. |
| Q020 | كيف يميز المحلل سطرين متطابقين من دون معرّف مصدر؟ | يضيف ترتيب التكرار إلى هوية النسخة التالية داخل الملف. تتكرر الهويات نفسها عند استيراد الملف ذاته. قد يندمج سطران متساويان من ملفين مستقلين. |

## ٣ · الطابور والتعافي

[مدير الأعمال](../../backend/jobs.py) · [واجهة المتابعة](../../frontend/src/importer.ts) · [اختبارات المهام](../../tests/test_import_jobs.py) · [حدود التثبيت](../../tests/test_import_commit_failures.py)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q021 | ما الفرق بين `POST /ingest` و`POST /ingest/jobs` تحت بادئة API؟ | ينتظر الأول نتيجة `imports.run` في الطلب. يقبل الثاني العمل في الخلفية ويعيد 202 مع معرّف يتتبعه المتصفح. |
| Q022 | ما الفرق بين اكتمال الرفع واكتمال الاستيراد؟ | يقيس `sendLog` أولًا نقل البايتات. تلي ذلك مراحل تأكيد التسجيل والتطبيع والتخزين والكشف وتثبيت النتيجة. قد يكتمل النقل ثم تفشل المعالجة. |
| Q023 | ما الذي يسبق إقرار قبول المهمة؟ | يحفظ `submit` المدخل والحالة الأولية ويتولى تثبيت صف المحاولة وسجل التدقيق. بعد ذلك يمكن إعادة ربط المتابعة بالمعرّف. |
| Q024 | ما الذي يحد تراكم الأعمال؟ | يفحص `submit` العمل المعلق وعدد الملفات ومساحتها. حد `MAX_PENDING` ثمانية. امتلاء الطابور ينتج 429 في مسار السعة. |
| Q025 | لماذا لا يعني انقطاع المتصفح إلغاء الدفعة؟ | توقف أداة الإلغاء المحلية استعلامات `watchImport`. يواصل العامل معالجة ما قُبل، ويحتاج الإلغاء المقصود إلى إجراء مستقل على المهمة. |
| Q026 | كيف يخفف المتصفح ضغط إعادة الاستعلام؟ | يفصل 500 مللي ثانية بين قراءات المتابعة الناجحة المستمرة. عند انقطاع الاتصال ينتظر ثانية ثم ثانيتين ثم أربعًا بحد أقصى خمس ثوانٍ، ويصفر العداد عند النجاح. |
| Q027 | ماذا تعني حالة `partial`؟ | رُفض بعض السجلات مع وجود سطر مقبول أو مكرر على الأقل. يمكن أن تكون المحصلة صفر إدراجات جديدة إذا كانت كل الأسطر السليمة مكررة. |
| Q028 | لماذا يميز المشروع بين إعادة المحاولة وإرسال دفعة جديدة؟ | يربط `retry_of` محاولة بالمحاولة السابقة للمشغّل نفسه ويقارن بصمة المحتوى. يسمح بتصحيح الصيغة عند الفشل أو القبول الجزئي أو الإلغاء. تحتاج البايتات المختلفة إلى رفع جديد. |
| Q029 | ماذا يحدث بعد توقف العامل أثناء التنفيذ؟ | يفحص `recover` المدخل المحفوظ وحالته ويعيد جدولة المؤهل من البداية. يحد `MAX_RESTARTS` تكرار التشغيل بعد الانقطاع بثلاث مرات. لا تمثل النسبة المحفوظة موضع متابعة داخل الملف. |
| Q030 | لماذا لا تُعاد كتابة النتيجة فور غياب رد `COMMIT`؟ | قد تكون قاعدة البيانات قد ثبتتها. يراجع العامل حالة المحاولة المخزنة ويتجنب التخلص من المدخل عند تعذر تأكيد المصير. يختبر المسار `test_lost_commit_ack_preserves_the_committed_success`. |

## ٤ · قواعد التنبيه وتفسير النتائج

[المحرك](../../backend/engine.py) · [التقاطعات](../../benchmarks/stable/portfolio.json) · [اختبارات الحدود](../../tests/test_engine.py) · [تعدد الحسابات](../../tests/test_pro_analysis.py)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q031 | كيف تختلف الملاحظة عن التنبيه؟ | الملاحظة حدث مؤرّخ. يضيف التنبيه قاعدة وإصدارًا وسببًا ومجموعة ملاحظات داعمة، ثم يتيح إسناده ومراجعته. |
| Q032 | كيف يضمن `detect` ترتيبًا قابلًا للتفسير؟ | يفرز المدخل حسب وقت الوقوع ثم المعرّف ويفحص هوية كل حدث مرة في اللقطة. يظل ترتيب المعرّفات عند تعادل الأوقات قرارًا تقنيًا. |
| Q033 | لماذا تستخدم CS-001 طابورًا ثنائي النهاية؟ | يحفظ `deque` تسلسل إخفاقات المضيف والعميل والحساب. يمكن حذف الأقدم وفحص آخر خمس ملاحظات ضمن خمس دقائق، مع فترة تهدئة للمجموعة. |
| Q034 | كيف تختلف نافذة CS-002؟ | تحتاج نجاحًا لاحقًا زمنيًا وثلاثة إخفاقات سابقة على الأقل في عشر دقائق للمجموعة نفسها. تستشهد بآخر ثلاثة مؤهلة والنجاح. |
| Q035 | من أين جاءت ستة أحداث مع أن مجموع روابط التنبيهين تسعة؟ | في العينة الأولى خمسة روابط والثانية أربعة. تتداخل المجموعتان بثلاثة معرّفات. يحفظ `link` الاتحاد 5 + 4 − 3 = 6. |
| Q036 | متى تشير CS-005 إلى تأخر السجلات؟ | تفحص آخر حدث معروف لمضيف متوقع عند وقت التقييم أو قبله. يجب أن يتجاوز عمره ساعة. غياب تاريخ معروف بالكامل لا يحقق الشرط. |
| Q037 | لماذا يراجع المحلل مصدرًا مشتركًا عند ظهور CS-011؟ | تعد القاعدة حسابات مختلفة لمضيف وعميل واحد خلال دقيقتين. قد تشترك عدة حسابات في عميل مشروع، لذلك يلزم سياق تشغيلي إضافي. |
| Q038 | كيف تفسر اقتران حدثين في CS-012؟ | ترتبط عملية تغيير حساب بأقرب دخول سابق للحساب والمضيف نفسيهما ضمن خمس عشرة دقيقة. تساوي الزمنين لا يحقق الأسبقية، والتقارب وحده لا يحدد الفاعل. |
| Q039 | لماذا تختلف بصمة التنبيه عن قائمة أحداثه؟ | تشتق `emit` الهوية من القاعدة وإصدارها وهوية الحدث النهائي. يمكن للدعم أن يتوسع دون إنشاء تنبيه آخر بالهوية نفسها. |
| Q040 | ما الذي تقيسه قائمة ATT&CK في لوحة المتابعة؟ | تعرض معرّفات تقنيات موسومة على قواعد مفعلة. تحتاج دقة الكشف واستدعاؤه إلى عينة مستقلة موسومة وحقيقة مرجعية وبروتوكول قياس منفصل. |

## ٥ · الاستعلام والسياق المتأخر

[الاستيراد](../../backend/pipeline.py) · [البحث](../../backend/search.py) · [الأحداث المتأخرة](../../tests/test_late_events.py) · [حساب الإجمالي](../../tests/test_search_totals.py)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q041 | لماذا لا يفحص `correlate` كل التاريخ عند كل دفعة؟ | يختار الدفعة وسياقًا مناسبًا لها لتقييد زمن العمل والذاكرة. قد يخرج حدث ذو صلة عن السياق المختار، ولذلك تُعرض حدود الإعادة. |
| Q042 | لماذا يُضاف هامش زمني قبل الدفعة وبعدها؟ | قد تَرِد ملاحظة قديمة بعد تخزين حدث لاحق. يضم الاستعلام أحداث دخول وتغيير حساب حول نطاق الدفعة بهامش 15 دقيقة على الجانبين. |
| Q043 | هل يعني `selected=5000` حتمًا أن السياق ناقص؟ | تطلب الدالة صفًا إضافيًا لتعرف هل فُقد شيء بسبب الحد. أقرأ `truncated` أيضًا، وأفصل ذلك عن حد قائمة المضيفين المتوقعين. |
| Q044 | ما الذي تختاره إعادة الفحص اليدوية؟ | أحدث 25 ألف إدراج حسب ترتيب المعرّفات من جميع الأنواع، مع استعلام إضافي لآخر ملاحظة للمضيفين المتوقعين ضمن حدهم. تُرتب الأحداث المختارة زمنيًا داخل المحرك. |
| Q045 | كيف تحفظ `_enrich` مراجعة المحلل؟ | تلحق المعرّفات الداعمة الجديدة وتدوّن السابقة والأحداث المطابقة في آخر نافذة. تبقي السجل والقرارات وتضيف إلى القضية عند ارتباطها. |
| Q046 | ما الفرق بين `host:lab-gateway` والكلمة الحرة؟ | يبحث المرشح في حقل المضيف بمساواة القيمة. تبحث الكلمة في النص المعدّ للبحث وتستطيع مطابقة سياق آخر. تختلف كلفة المسارين على البيانات الكبيرة. |
| Q047 | لماذا يستبعد البحث لحظة `until`؟ | يمثل الفترة من بداية مضمنة إلى نهاية مستبعدة. يمكن تقسيم يوم إلى فترتين متجاورتين من دون احتساب السجل الحدّي مرتين. |
| Q048 | لماذا قد يختلف منحنى التنبيهات عن منحنى الأحداث؟ | يقسم `overview` المدة إلى 24 فترة. يعد الحدث حسب الوقوع والتنبيه حسب الإنشاء. يمكن لاستيراد قديم الآن أن يظهر في توقيتين، وللتدريب سياسة توقيت خاصة. |
| Q049 | متى يتجنب `search` استعلام عد مستقل؟ | إذا كانت الصفحة أقصر من الحد وتحوي صفوفًا أو كانت الصفحة الأولى، يستنتج الإجمالي من الإزاحة وعدد العناصر. تحتاج صفحة لاحقة فارغة إلى عد حقيقي. |
| Q050 | كيف تقرأ إشارة `spikes` التجريبية؟ | تقارن [الدالة](../../backend/intelligence.py) آخر قيمة بوسيط القيم السابقة مضافًا إليه الأكبر من 5 أو سقف ثلاثة انحرافات مطلقة وسيطية بعد التحجيم. التجاوز الصارم يدعو للمراجعة فقط. |

## ٦ · تحليل الملفات والشبكة والاستخبارات

[تحليل المحتوى](../../backend/analysis.py) · [TCP](../../backend/tcp.py) · [STIX](../../backend/intelligence.py) · [عينات التوافق](../../benchmarks/stable/rules.json) · [اختبارات التحليل](../../tests/test_pro_analysis.py)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q051 | ما الفرق بين Sigma وYARA في هذا المشروع؟ | يطبق المحرك شروط Sigma المدعومة على حقول أحداث مطبّعة. يتعامل عامل YARA مع بايتات ملف محلي ضمن لغة مقيدة. تختلف أنواع المدخلات والمخرجات بين المسارين. |
| Q052 | ما حدود التعبير عن الشروط في Sigma؟ | يقبل `sigma` تحديدات مسماة وتركيبًا منطقيًا ومعدّلات محددة مثل `startswith` ومقارنات عددية. يَرفض تعبيرات مثل المطابقة النمطية غير المدعومة. راجع سجل الأمثلة لكل عملية. |
| Q053 | كيف تدافع عن وصف دعم YARA بأنه جزئي؟ | يسمح [validate](../../backend/yara_worker.py) بما بين حرفية ASCII واحدة وثمانٍ طول كل منها 4 إلى 128، وشروط محددة. لا يشمل ذلك الاستيرادات أو الحلقات أو التعابير النمطية. |
| Q054 | كيف تختلف علامة `LabMarker` عن CS-008؟ | تفحص الأولى ظهور النص التدريبي `SENTINEL_TEST` داخل الملف. تقارن الثانية حقل بصمة داخل حدث ببصمة عينة تدريب أخرى محددة. قد يطابق أحدهما دون الآخر. |
| Q055 | هل ارتفاع Entropy يكفي لتصنيف ملف؟ | إنه وصف لتوزيع البايتات. قد تتشابه بيانات مضغوطة مشروعة مع ملفات أخرى بهذا المقياس. أضم النوع والحجم والبصمة والمصدر إلى التفسير. |
| Q056 | ما الفرق بين `packet_count` وطول `packets`؟ | الأول عدد الحزم المقروءة، والثاني طول معاينة محدودة بأول 500. أراجع `truncated` والعد الكلي قبل تفسير غياب سجل. |
| Q057 | كيف يحسب `pcap` المعدل الزمني؟ | يقسم عدد البايتات الملتقطة على المدة بين أصغر وأكبر طابع زمني. عند انعدام المدة يرجع قيمة فارغة لأن المقام يساوي صفرًا. |
| Q058 | كيف يعالج `_Epoch` الفجوات في TCP؟ | يحفظ المقاطع وإزاحاتها ويحسب الفجوة حسابيًا. لا يملأ الفراغ ببايتات متخيلة. يحد غياب البداية أو تعارض التداخل من الثقة في تصنيف البروتوكول. |
| Q059 | ماذا يستورد `stix_observables`؟ | مؤشرات بسيطة أو قيمًا من كائنات مدعومة في STIX 2.1 تشمل عناوين IP ونطاقات وروابط وبصمات. يفكك بعض الكائنات إلى أكثر من قيمة تبدأ غير نشطة للمراجعة. |
| Q060 | هل تصدير STIX يعيد الوثيقة الأصلية؟ | يبني `stix_bundle` كائنات ملاحظة مختصرة من القيم المحلية بمعرّفات مشتقة منها. قد تغيب معلومات الثقة والملاحظات والعلاقات الأصلية، فلا يُستخدم التصدير وحده لأرشفة المصدر. |

## ٧ · القضايا والصلاحيات والتقارير

[الأدوار](../../backend/auth.py) · [مجال الرؤية](../../backend/access.py) · [العمليات](../../backend/operations.py) · [اختبارات القضايا](../../tests/test_case_access.py)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q061 | كيف ترتبط صلاحية الدور بعضوية القضية؟ | يحدد الدور العمليات المتاحة على المورد. تضيف القضية قيدًا على من يستطيع القراءة أو التحرير، مع امتيازات عامة للمسؤول. عضوية محرّر لا تضيف قدرة يفتقدها الدور. |
| Q062 | هل يصبح اسم `owner` عضوًا في القضية؟ | `owner` تسمية تشغيلية للإسناد. تحتفظ `_members` بمعرّفات مستخدمين رقمية وأدوار عضويتهم. لا ينشئ الإسناد وحده عضوية. |
| Q063 | من يتولى تعديل قائمة الأعضاء؟ | يحتاج `set_access` صلاحية تعديل القضايا وعضوية مدير أو امتياز المسؤول. يتحقق من الأسماء الفعالة وتفرّدها وملاءمتها قبل تسجيل التغيير. |
| Q064 | لماذا تظل الأحداث الخام مشتركة؟ | صُمم المختبر لمساحة واحدة. يقيد التطبيق القضية وروابطها وقراءة أدلتها، وتظل الملاحظات الأساسية متاحة لمستخدمي المساحة. يجب فصل بيئات الجهات المختلفة. |
| Q065 | ماذا يضيف `present` بعد اختيار الصفوف؟ | يحذف بيانات الوصول الداخلية ويضيف أعلامًا مثل `can_edit` و`can_manage` بحسب السياق. تستعمل الواجهة النتيجة لبناء عناصر التحكم المناسبة. |
| Q066 | لماذا يعيد `promote` الاستعلام قبل تحويل البحث إلى قضية؟ | قد تتحرك نافذة الساعات منذ عرض النتائج. يعيد تطبيق المعايير على المعرّفات المختارة ويوقف التحويل إذا لم تعد كلها مطابقة. |
| Q067 | ماذا يمنع تكرار حدث مرتبط مباشرة وبواسطة تنبيه؟ | يجمع `link` المعرّفات كمجموعة ويربط المعرّفات الجديدة. يحمي مفتاح `incident_events` المركب فرادة الزوج على مستوى جدول الربط. |
| Q068 | كيف يفحص `validate_state` قائمة المهام؟ | يجب أن تكون أسماء المهام فريدة وأن تندرج كل مهمة مكتملة ضمنها. يبقى تقدير جودة المهمة ومصداقية إنجازها مسؤولية المراجع. |
| Q069 | ما الفرق بين تقرير قضية بعينها وتقرير قائمة؟ | يحمل الأول روابط التنبيهات والملاحظات وبصمات الأدلة ورؤوس الحيازة. يأخذ تقرير القائمة أحدث 50 سجلًا عمومًا، وخمسة للشبكة، مع إجمالي النطاق. |
| Q070 | ماذا يحدث للتقرير بعد تغيّر العضوية؟ | تبقى بيانات اللقطة كما كانت. تسجل `sources` الاعتماد على موارد مرتبطة، وتعيد `visible` تقييم إمكانية عرضها وفق الصلاحية الحالية، بما يشمل قيود بعض الملخصات. |

## ٨ · الأدلة والثقة والاحتفاظ

[الإيصال](../../backend/operations.py) · [فحص التوقيع](../../backend/seal.py) · [الثقة داخل التطبيق](../../backend/assurance.py) · [سياسة الاحتفاظ](../../backend/retention.py) · [الاختبارات](../../tests/test_signatures.py)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q071 | متى تصبح نسخة الملف دليلًا في الخزنة؟ | عند اختيار مسار الأدلة وتوفير القضية والمصدر. ينشئ `upload` ملفًا خاصًا باسم مولد ويربط بيانات البصمة والحيازة بالقضية. استيراد الأحداث وحده يؤدي وظيفة أخرى. |
| Q072 | لماذا قد يوجد إيصالان لنفس البايتات؟ | يمكن لقضيتين استلام نسختين متطابقتين. لكل إدخال هوية ومصدر وسجل حيازة خاص به، ولو تساوت بصمتا المحتوى. |
| Q073 | ماذا يراجع `verify` عند اختيار التحقق؟ | يراجع اتساق السلسلة والملكية ومراجع القضية والدليل، ثم يقارن الحجم وSHA-256 وSHA-512 عند نجاح المراحل السابقة. يسجل نتيجة تحقق جديدة. |
| Q074 | كيف يبقى الملف ثابتًا ويتغير رأس السلسلة؟ | تضيف عملية نقل الحيازة أو التحقق سجلًا مؤرخًا. تشتق بصمته من البيانات والبصمة السابقة، فيتغير الرأس حتى مع تطابق الملف. |
| Q075 | ما الفرق بين `db.signed` وEd25519؟ | تستخدم الأولى SHA-256 لسلسلة تجزئة محلية. يوقّع المشغّل الإيصال بمفتاح خاص خارج التطبيق، ويتحقق `seal.inspect` منه بمفتاح عام تحددت الثقة به بشكل مستقل. |
| Q076 | ما الذي يدخل الرسالة الموقعة؟ | تسلسل `message` مخطط الحزمة والإيصال ومعرّف المفتاح بصيغة JSON معيارية خاصة بالمشروع ذات ترتيب ثابت للمفاتيح، فتتطابق الرسالة عند الفحص والتوقيع. |
| Q077 | كيف تشرح حالات التحقق الأربع؟ | `valid` اجتاز الفحص بمفتاح موثوق. `unsigned` إيصال بلا توقيع. `untrusted` مفتاح غير موجود في مجموعة الثقة الحالية. `failed` تعذر اعتماد المادة أو لم تتطابق مع نقطة المقارنة. |
| Q078 | لماذا يتطلب الإيصال القديم فحص الحداثة؟ | قد يصح توقيع لقطة سابقة بالنسبة إلى ملفها. تقارن الخدمة البصمة بأحدث إيصال تولده. يحتاج الفحص المستقل إلى نقطة تحقق حديثة لمعرفة أن السجل تقدم. |
| Q079 | ما الذي يبقى مجهولًا بعد نجاح التوقيع؟ | ارتباط المفتاح بهوية واقعية، وصحة وصف المصدر، وتوقيت الجمع الأصلي. توفّر هذه الأمور إجراءات خارجية. لا يوفر التوقيع تشفيرًا للتخزين. |
| Q080 | ما المواد التي تشملها المراجعة اليدوية للاحتفاظ؟ | تنحصر في نتائج `files` و`network` المشتقة. تُراعى الحداثة والحجز وارتباط البصمة بالأدلة وإشارات التقارير. تظل الخزنة خارج الإزالة وتسبق العملية نقطة استرجاع. |

## ٩ · الواجهة والتدريب وقابلية الوصول

[الواجهة العامة](../../frontend/src/main.tsx) · [دوال العرض](../../frontend/src/lib.ts) · [البحث في الدروس](../../frontend/src/views.tsx) · [إنشاء المختبر](../../backend/lab.py) · [اختبارات الواجهة](../../frontend/e2e/console.spec.ts)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q081 | ماذا يحدث إذا وصل اسم صفحة مجهول إلى `route`؟ | تختار الدالة `overview` افتراضيًا من [سجل الصفحات](../../frontend/src/pages.ts). يظل فصل اسم الصفحة عن معاييرها مفيدًا للروابط المحفوظة. |
| Q082 | لماذا تستخدم الدالة `query` كائن `URLSearchParams`؟ | كي تحفظ النص العربي والرموز مثل علامة الجمع والعطف داخل قيمة المرشح عند ترميزها. تستبعد القيم النصية الفارغة. |
| Q083 | كيف يحد `useData` من ظهور نتيجة طلب قديم بعد تبديل الصفحة؟ | يستعمل `AbortController` لكل دورة، ويوقف الطلب عند التنظيف ويفحص إشارة الإلغاء قبل تحديث الحالة. |
| Q084 | ما وظيفة `useDelay` في مدخل نص متغير؟ | يؤخر تحديث القيمة افتراضيًا 250 مللي ثانية ويلغي المؤقت السابق عند تغيرها. يقلل عدد الاستعلامات المتتابعة عند الكتابة السريعة. |
| Q085 | لماذا قد يختلف الوقت في الشاشة عن JSON؟ | تستخدم `date` إعداد التوقيت المحلي في المتصفح. يستفيد المحقق من الطابع الكامل بتوقيت UTC لضبط الترتيب بين جهازين مختلفين. |
| Q086 | كيف تحافظ الواجهة على معنى أخطاء الاستيراد عند تبديل اللغة؟ | تحوّل [importMessage](../../frontend/src/importMessages.ts) الرسائل المعروفة إلى عبارات عرض. يمكن الاحتفاظ بالقيمة الأصلية للتوثيق، ولا يُترجَم محتوى التحقيق الحر بالتخمين. |
| Q087 | كيف يجد البحث بطاقة برقم مكتوب بالأرقام العربية؟ | تطبع `filterLessons` مجموعتين من الأرقام العربية إلى أرقام ASCII، وتحذف التطويل وحركات شائعة، وتطابق كل كلمات البحث في حقول باللغتين. |
| Q088 | لماذا تحتاج إلى صفحتين لرؤية 30 بطاقة؟ | حجم الصفحة 25 بطاقة. مع صلاحية كاملة ودون مرشحات يظهر 25 ثم خمسة. قد تنقص النتائج مع تضييق المستوى أو نطاق القضايا المتاحة. |
| Q089 | كيف تتغير البطاقات العشر القديمة عند الترقية؟ | يتعرف `update_exercises` على المجموعة المدعومة عند طلب التحديث. يعيد `populate` استخدام المراجع الأصلية ويضيف البطاقات الجديدة. لا ينشئ دفعة أحداث أخرى. |
| Q090 | هل يكفي اجتياز axe لتأكيد قابلية الوصول؟ | يشير إلى نتيجة القواعد الآلية المطبّقة على الحالات المختبرة فقط. ينبغي أيضًا التحقق من ترتيب التركيز والعودة بعد إغلاق الحوارات وقراءة الحالة الفعلية بقارئ شاشة. |

## ١٠ · الجودة والقياس والاستعادة

[القياس](../../scripts/benchmark_pro.py) · [SQLite](../../backend/backup.py) · [PostgreSQL](../../backend/pg_backup.py) · [الاستعادة](../../tests/test_recovery_pro.py) · [فحوص التكامل](../../.github/workflows/ci.yml)

| الرمز | السؤال | إجابة تستند إلى المشروع |
| --- | --- | --- |
| Q091 | ماذا يثبت `scripts.portfolio_check`؟ | توافق مسار API المتزامن مع عينة محددة من الاستيراد حتى تقرير القضية في SQLite مؤقتة. يحتاج مسار الخلفية وسلوك لوحة المفاتيح إلى اختبارات مستقلة. |
| Q092 | كيف تقرأ تغطية العبارات؟ | هي نسبة العبارات التي سجل المتتبع تنفيذها. يمكن أن تنفذ عبارة بتوقع ضعيف أو في فرع واحد. أراجع الأسطر الغائبة وأنواع المدخلات وتغطية العمال المنفصلين. |
| Q093 | كيف تحسب `summary` المئين 95 لمئة زمن؟ | ترتب القيم تصاعديًا وتأخذ القيمة الخامسة والتسعين بترقيم يبدأ من واحد. تحفظ العينات الأصلية أيضًا لتمكين إعادة الحساب. |
| Q094 | لماذا لا يكفي زمن p99 واحد لتقدير السعة؟ | في مئة عينة يمثل القيمة قبل الأخيرة بعد الترتيب. يتأثر الذيل بالتخزين المؤقت والمنافسة وتوزيع المدخلات. يلزم تكرار مضبوط وعرض الأحمال والأخطاء. |
| Q095 | كيف تفصل زمن الإدراج عن الكشف في نتائج الدفعة؟ | أقرأ `parse_ms` و`insert_ms` و`detect_ms` في `pipeline.ingest`. يشمل الأخير اختيار السياق وتشغيل الارتباط وتسجيل الروابط. ينتظر الطلب الكامل أيضًا النقل والتثبيت. |
| Q096 | ما وظيفة `source_fingerprint` في القياسات؟ | يجمع مسارات وبصمات وحدات Python في `backend` و`scripts` وملف `uv.lock`. يساعد على مقارنة مصدرين لهذا الحمل، ولا يغطي كل ملفات الواجهة والتوثيق. |
| Q097 | لماذا يُرفض النسخ مع مهمة خلفية معلقة؟ | لا تشمل النسخة ملفات المدخل المؤقتة. قد تتطلب استعادة صف عمل غير مكتمل بايتات غير متاحة، فيفحص `reject_pending_imports` الحالات قبل اعتماد النسخة. |
| Q098 | ما الذي تراجعه استعادة SQLite؟ | تفحص بصمة قاعدة البيانات وسلامتها وسلامة العلاقات وغياب الجلسات وتطابق جرد الأدلة. تنسخ كل ملف إلى مجلد جديد مع مراجعة بصمته. |
| Q099 | كيف يختلف استرجاع PostgreSQL؟ | يعتمد على ملفات `COPY` للبيانات وجرد جداول وقاعدة وجهة فارغة مرحّلة إلى المراجعة نفسها. تُستثنى الجلسات ويُفحص جرد ملفات الأدلة. |
| Q100 | هل يكفي Git Bundle لاستئناف تحقيق بعد فقد الجهاز؟ | يحفظ تاريخ الشيفرة والمراجع المضمّنة. يحتاج التحقيق إلى نسخة تشغيلية خاصة من البيانات والأدلة وإلى مواد الثقة المحفوظة بإجراءات مستقلة. يراجع المشغّل بعد الاستعادة روابط القضية والبصمات. |

<!-- english -->

## Interview guide

Use these prompts after running the code. Describe the project as Codex-assisted and distinguish what you personally practiced from what you reviewed. The strongest demonstration is a prediction about a small input followed by a check against the actual output.

### System design

**Why a modular monolith?**  
A single local service keeps a login, an import, its detections and its case references in one deployment. SQLAlchemy provides a common transaction boundary. The tradeoff is contention during long imports. A process-local lock does not coordinate multiple workers. The bounded queue supports retries in one process. Scaling across processes would need shared ownership, transaction and retry coordination.

**Which data belongs in columns?**  
Frequent filters and joins benefit from indexed fields such as event time, source and host. Source-specific fields stay in a JSON document. The storage layer selects JSONB for PostgreSQL. Broad substring searches over serialized JSON are expensive. Explain this using the [benchmark workload](../PERFORMANCE-BENCHMARK.md), including its warm-up, local test client, page size and synthetic data mix.

**Why do alert and event counts differ?**  
A threshold aggregates multiple observations. Two rules may share the same records and a rule may suppress repeated triggers. A case deduplicates event IDs. The [recorded exercise](../../benchmarks/stable/portfolio.json) demonstrates five references plus four references yielding six independent rows.

### Analyst workflow

**How does the dashboard handle time?**  
The backend creates 24 buckets over the chosen window. Events use occurrence time and alerts use creation time. Seeded alert dates simulate historical activity. Totals such as inventory and active incidents have broader scope. The browser formats timestamps for the local time zone. Check UTC when reconstructing an incident.

**What happens when one line is malformed or the upload repeats?**  
Line-oriented parsing counts individual errors and returns a bounded sample. Invalid whole-file structure can reject the import. The pipeline fingerprints both the source and normalized records, checks for existing rows and only inserts new ones. Replaying the sample after a successful import creates no second case or new alerts. Truly identical observations with no upstream identifier remain ambiguous.

**What does the authentication detector actually prove?**  
CS-001 groups five failures within five minutes by account, source IP and host. CS-002 requires a later successful sign-in and at least three earlier failures within ten minutes. The first is a burst, the second a sequence. Confirm account ownership and expected client behavior independently. Late records can change the available context and replay is bounded.

**How do Sigma and YARA differ here?**  
Sigma selections operate on normalized event fields. Named selections combine through a restricted Boolean grammar. YARA inspects supplied bytes in a resource-limited subprocess using one to eight bounded ASCII literals per rule. A literal match is a review signal. Explain one rejected operation for each using the [detection guide](../DETECTION-ENGINE.md) and [file guide](../DIGITAL-FORENSICS.md).

**What does ATT&CK coverage measure?**  
The dashboard gathers distinct technique identifiers annotated on enabled rules. A label connects a condition to a possible behavior. Measuring detection efficacy would require held-out positive and negative cases, observed false positives, a known population and a declared evaluation protocol.

**How do indicators, hunts and assets fit together?**  
The detector checks relevant fields against active, unexpired local indicators. A hunt stores bounded filters and analyst notes. Open a matching observation to inspect its host or start a case. The asset record describes inventory and last observed events. No background reachability check takes place.

**How do you investigate a packet capture?**  
Start with supported link type, frame count, duration and protocol distribution. Inspect directions, timestamps and ports. The demo uses six synthetic frames. Truncated previews, fragmented packets and missing stream context limit conclusions. DNS metadata alone says nothing about execution.

**How should an analyst handle a reported configuration issue?**  
An imported setting needs a source, a finding grounded in the submitted value and an owner who can confirm current state. The local review function records recommendations. It cannot inspect the actual control or apply a change. Document the decision and reassess with newly authorized evidence.

### Security and trust

**How is a session protected?**  
Passwords use Argon2 through the configured library. A random opaque session token is returned in an HttpOnly, SameSite Strict cookie. The database holds the token digest and an expiry. Requests check that the account remains enabled. Password changes revoke tickets. The local service relies on loopback access. Review transport and origin assumptions before considering any network deployment.

**How would you test permissions?**  
Read the [role and membership matrix](../PERMISSION-MATRIX.md) alongside the [case regression checks](../../tests/test_case_access.py). Trace one case, its evidence and its saved report through a membership change. The current workspace is shared across authorized users and does not implement per-tenant isolation.

**How strong is the chain of custody?**  
Verification checks the current file against the stored digest and reconstructs the previous-hash chain. The application tracks receipt, transfers and checks. A storage administrator could rewrite and recompute an unkeyed chain. The [offline Ed25519 workflow](../SIGNING.md) can bind a receipt to a trusted key. Keep an independent checkpoint to evaluate freshness. Preserve the original separately.

**What could leak through a report?**  
The export cleaner excludes selected raw fields and the renderer escapes HTML or guards spreadsheet formula prefixes. Usernames, timestamps, free-text notes and client addresses may still reveal private context. Inspect the exact exported file before sharing. Reports are saved snapshots. Generate a new one after changing the case.

### Testing and recovery

**What would you show if the browser failed?**  
Use `uv run --frozen python -m scripts.portfolio_check` and explain its temporary SQLite database, random test account and local API calls. Point to [the browser suite](../../frontend/e2e/console.spec.ts) separately. A passing API exercise alone cannot establish keyboard navigation or responsive behavior.

**How do you restore an investigation?**  
Distinguish a Git source bundle from the runtime database and evidence. The offline SQLite snapshot stores the database and referenced evidence files with digest checks, omits active sessions and restores into a new directory. Protect that backup separately from the public repository. Verify the case count and one evidence digest after recovery.

**What is the experimental statistics check?**  
[The statistical helper](../../backend/intelligence.py) compares a final event count with a baseline median from earlier buckets. It uses three scaled median absolute deviations, with a minimum margin of five events. A value strictly above the threshold invites review. A daily usage cycle, small baseline or incomplete bucket can distort this comparison. The helper does not train a classifier or raise an incident.

**Where would machine learning help?**  
Start by measuring whether manual prioritization misses relevant findings. Build independently labeled development and test sets, prevent near-duplicate leakage and compare false positives and review time against existing rules. No model performance should be inferred from the training generator or one synthetic benchmark.

### Questions to practice on the candidate

**Can a retry create duplicates?** Compare the two attempt IDs, shared file digest and event fingerprints. Within-file ordinals preserve repeated identical lines. Across files without stable IDs identical records can collapse. Explain why this is weaker than source offsets.

**How do you know a restored case is usable?** Open [the PostgreSQL drill](../../benchmarks/postgres-recovery.json). Trace the link rows, two role checks, eleven evidence digests and invalidated session. Rehearse the damaged archive path in a disposable environment. A matching local digest alone cannot prove who acquired a file.

**Which database is faster?** Name the workload, size and percentile first. Contrast the indexed host filter and one substring scan. Four clients overlap but writes serialize. Show the raw release measurements and explain what a 100-sample p99 leaves uncertain. Do not present a production capacity estimate.
