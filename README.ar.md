<p align="center"><img src="frontend/public/sentinel.svg" width="72" alt="Cyber Sentinel"></p>
<h1 align="center">CYBER SENTINEL</h1>

[English](README.md) · [الإصدار 1.1.0](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.1.0) · [تنزيل المصدر](https://github.com/Vantyric/CYBER-SENTINEL/releases/download/v1.1.0/CYBER-SENTINEL-ULTIMATE-SOURCE.zip) · [فيديو الجولة](https://github.com/Vantyric/CYBER-SENTINEL/releases/download/v1.1.0/CYBER-SENTINEL-TOUR.webm) · [دليل المستخدم](docs/USER-GUIDE.ar.md) · [دليل المطوّر](docs/DEVELOPER-GUIDE.md)

**كيف تربط تنبيهًا بالدليل الذي يفسّره؟** خمس محاولات دخول فاشلة يتبعها نجاح. تعلّم كيف تتحوّل ستة سجلات إلى تنبيهين وقضية وتقرير يمكن لزميلك مراجعته.

مشروع تعليمي مستقل من Vantyric بمساعدة Codex للطلبة والمدربين والمحللين. لكل مستخدم نسخة محلية وحساب خاص به دون اشتراك أو مفتاح تفعيل أو حساب للمطوّر. يتضمن التدريب ٢٦٢٥ حدثًا و٨٦ تنبيهًا و٧ قضايا و١١ دليلًا اصطناعيًا.

![لوحة المختبر التعليمي بالعربية](screenshots/guide/ar-overview.png)

## أول تشغيل

1. ثبّت [uv](https://docs.astral.sh/uv/getting-started/installation/) و[Node.js 24 مع npm](https://nodejs.org/en/download). المشغّل يستخدم Python 3.13 ويحتاج اتصالًا لتنزيل التبعيات في المرة الأولى.
2. [نزّل الحزمة وتحقق من بصمتها](docs/DEPLOYMENT-GUIDE.md) وفك الضغط. شغّل `bash Start.command` في مجلد المصدر على macOS أو Linux، أو `.\Start.cmd` في PowerShell على Windows. يتولى المشغّل التثبيت وبناء الواجهة عند الحاجة. لاستخدام Git على ماك أو لينكس نفّذ

```sh
git clone --branch v1.1.0 https://github.com/Vantyric/CYBER-SENTINEL.git
cd CYBER-SENTINEL
bash Start.command
```

3. اختر مجلدًا خاصًا جديدًا خارج المصدر أو اقبل الافتراضي. اختر `ar` ثم `sqlite` ثم اسم المدير وعبارة مرور فريدة من ١٥ إلى ١٢٨ محرفًا مرتين. اختر 2 للتدريب أو 1 لمساحة فارغة. افصل بيانات التدريب عن أي مواد خاصة.
4. بعد جاهزية الخادم افتح [الواجهة المحلية](http://127.0.0.1:8765) على الجهاز نفسه. سجّل الدخول وافتح المساعدة والجولة. انتظر اكتمال الاستيراد ثم سجّل الخروج وأوقف الخادم عبر Control+C. أعد اختيار المجلد ذاته عند العودة. إذا كان المنفذ مشغولًا استخدم `bash Start.command --port 8790` وافتح الرابط المطبوع.

[التثبيت وDocker Compose والتحديث والإزالة](docs/DEPLOYMENT-GUIDE.md) · [النسخ والاستعادة](docs/RESTORE-GUIDE.md) · [تعذر فتح الموقع](docs/TROUBLESHOOTING.md)

## جرّب أول قضية

استورد [المثال المكوّن من ستة أسطر](sample-data/log-ssh.txt) من الأحداث بصيغة SSH. أعد الاستيراد لتجد ستة تكرارات. ابحث في التنبيهات عن `host:lab-gateway` وافتح النتيجتين. أنشئ قضية بهما وأرفق الملف ضمن الأدلة. تحقق من النسخة ثم أنشئ تقريرًا وطابق البصمة. راجع [العرض العملي](docs/portfolio/DEMO-WALKTHROUGH.md) أو [الاختبار التنفيذي](scripts/portfolio_check.py).

| الأقسام | المهمة |
|---|---|
| نظرة عامة والأصول | تابع الحجم وأوقات المراجعة والإغلاق والقضايا المتأخرة وسياق المضيف. |
| الأحداث والتنبيهات والقواعد | [استورد السجلات](docs/SUPPORTED-LOG-FORMATS.md) وحدد الوقت وراجع [الكشف](docs/DETECTION-ENGINE.md) و[نطاق الإعادة](docs/CORRELATION-ENGINE.md). |
| الحوادث والأدلة والتقارير | اضبط [صلاحيات القضية](docs/PERMISSION-MATRIX.md) وافحص [التوقيع](docs/SIGNING.md) وصدّر لقطة ثابتة. |
| الصيد والاستخبارات | احفظ [الاستعلام](docs/THREAT-HUNTING.md) وراجع [مصادر المؤشرات](docs/THREAT-INTELLIGENCE.md). |
| الشبكة والملفات | افحص [لقطة محفوظة](docs/NETWORK-ANALYSIS.md) و[بيانات الملف](docs/STATIC-FILE-ANALYSIS.md) دون تشغيله. |
| المختبر والإعدادات | تعلّم عبر [٣٠ تمرينًا](docs/TRAINING-LAB.md) مع [نقاط مراجعة](docs/TRAINING-CHECKPOINTS.md) وأدر الحسابات والاستيراد و[الاحتفاظ](docs/RETENTION.md). |

![مركز متابعة القضايا](screenshots/guide/ar-incidents.png)

## كيف يعمل

```mermaid
flowchart LR
 Browser[React · عربي / English] -->|Loopback| API[FastAPI]
 API --> Cases[Events · Cases · Reports]
 API --> Queue[Import jobs]
 Queue --> Parse[Offline readers]
 Parse --> Rules[Rules and correlation]
 Rules --> DB[(SQLite or PostgreSQL)]
 Cases --> DB
 Cases --> Vault[Local evidence directory]
```

خادم Python وFastAPI وPydantic مع SQLAlchemy وAlembic وواجهة React وTypeScript وVite. طالع [البنية](docs/ARCHITECTURE.md) و[البيانات](docs/DATA-MODEL.md) و[٣٧ عملية للواجهة البرمجية](docs/API-DOCUMENTATION.md) و[الإصدارات](docs/DEPENDENCIES.csv) و[تجربة ترتيب الشذوذ](docs/AI-ENGINE.md).

تشمل [الفحوص](docs/TEST-RESULTS.md) ٥١٢ اختبار بايثون و٤٩ للواجهة ورحلات المتصفح والاستعادة. في [تجربتين محليتين بمليون صف](docs/PERFORMANCE-BENCHMARK.md) بلغ المعدل ١٣٩٣٥ صفًا في الثانية على SQLite و١٧٧٣٠ على PostgreSQL. تتغير النتيجة بتغيّر الجهاز والحمل.

## أسئلة متكررة

**لماذا لا يفتح الرابط؟** نزّل التطبيق وشغّله أولًا. يعرض GitHub الكود والوثائق، ويعمل الخادم على حاسوبك فقط.

**ما الأنظمة المختبرة؟** ماك Apple Silicon محليًا وLinux وCompose في [الفحوص الآلية](https://github.com/Vantyric/CYBER-SENTINEL/actions/workflows/ci.yml) مع اختبارات مختارة على Windows. بقيت تجربة سطح مكتب Windows وIntel وWSL2 ونطق VoiceOver وDocker على ماك دون تحقق كامل.

**هل أفتحه للإنترنت؟** أبقه محليًا في بيئة واحدة موثوقة. بعض السجلات مشتركة. احمِ القرص والنسخ والمفاتيح. اقرأ [القيود](docs/KNOWN-LIMITATIONS.md) قبل استخدام أي بيانات خاصة.

**كيف أساهم؟** استخدم [بلاغًا ببيانات مصطنعة](https://github.com/Vantyric/CYBER-SENTINEL/issues/new/choose) أو [القناة الخاصة](SECURITY.md) للمعلومات الحساسة. راجع [المساهمة](CONTRIBUTING.md) و[السلوك](CODE_OF_CONDUCT.md) و[الخطة](docs/DEVELOPMENT-ROADMAP.md) و[التغييرات](RELEASE-NOTES.md) و[التقييم](docs/QUALITY.md).

الكود الأصلي تحت [MIT](LICENSE). احتفظ بالإشعار عند توزيع النسخ وراعِ [تراخيص الأطراف الأخرى](THIRD-PARTY-NOTICES.md). استخدم فقط مواد تملك حق التعامل معها.
