# من ملف إلى قرار قابل للمراجعة

ابدأ بملف [العينة](../../sample-data/log-ssh.txt) و[نتيجة اختبار العرض](../../benchmarks/stable/portfolio.json). اختر معرّف حدث من التقاطع بين مجموعتي التنبيهين. اتبعه حتى `case_event_ids`، ثم تتبّع بصمة الملف إلى `source_and_report_sha256`. لا تخلط بصمة الملف ببصمة الحدث أو التنبيه.

## Architecture · حدود التنفيذ

```mermaid
flowchart TB
    UI["React + TypeScript / Vite"] -->|HTTP loopback| API["FastAPI /api/v1"]
    API --> POLICY["auth + access"]
    POLICY --> READ["search + reporting"]
    POLICY --> LOCK["Process writer lock"]
    LOCK --> OPS["operations + imports"]
    LOCK --> QUEUE["jobs.Manager"]
    QUEUE --> STORE["pending-imports"]
    QUEUE --> PIPE["pipeline"]
    OPS --> PIPE
    PIPE --> DEC["parsers + engine"]
    DEC --> EVTX["EVTX worker"]
    OPS --> ANALYSIS["analysis + tcp"]
    ANALYSIS --> YARA["YARA worker"]
    READ --> SQL["SQLAlchemy / SQLite or PostgreSQL"]
    PIPE --> SQL
    OPS --> SQL
    OPS --> VAULT["Evidence copies"]
    OPS --> RECEIPT["Custody manifest"]
    RECEIPT --> OFF["Offline signing and verification"]
    BACKUP["Offline CLI backup"] --> SQL
    BACKUP --> VAULT
```

الأسهم تبين التبعيات أو انتقال البيانات. يحتفظ التطبيق بحالة العمل في قاعدة واحدة وخزنة محلية. يشترك الطلب المعدّل ومستهلِك مهام الاستيراد في قفل داخل عملية واحدة، ويأخذ كل منهما القفل في دوره. يمر طلب الإلغاء بمسار إشارة منفصل. تتولى عمليات قصيرة مستقلة قراءة EVTX وفحص YARA. التوقيع والنسخ التشغيلي مهمتان منفصلتان عن خدمة HTTP.

## Data flow · من الرفع إلى التقرير

```mermaid
flowchart TD
    A["Editor / sendLog"] --> B["POST /ingest/jobs"]
    B --> C["Private bytes + queued attempt"]
    C --> D["202 and attempt ID"]
    D --> E["watchImport / GET status"]
    C --> F["Worker + current permission check"]
    S["POST /ingest via test client"] --> T["imports.run / attempt"]
    T --> G["pipeline.ingest"]
    F --> G
    G --> H["Parse / normalize / fingerprints"]
    H --> I{"New events?"}
    I -->|Yes| J["Store rows and correlate bounded context"]
    I -->|No| K["Record counts and errors"]
    J --> K
    K --> L["Commit result and audit"]
    F -->|Cancellation before commit| M["Roll back and record outcome"]
    L --> N["Review alerts / link a case"]
    N --> O["Attach copy / verify custody"]
    O --> P["Report snapshot + source references"]
```

`202` تعني قبول التسجيل. قد تبدأ المعالجة قبل وصول الرد للمتصفح. يقرأ المتصفح حالة المهمة حتى يصل إلى حالة نهائية. عند الانقطاع يمكن الرجوع للسجل. إذا تعذّر تأكيد نتيجة التثبيت، يُراجع الصف المخزّن قبل إعادة التنفيذ أو التخلص من الملف. لا تحوّل فقد الاتصال إلى استنتاج بفشل الدفعة.

## ERD · العلاقات المقيّدة في قاعدة البيانات

```mermaid
erDiagram
    users ||--o{ sessions : owns
    users ||--o{ attempts : submits
    imports ||--o{ events : supplies
    incidents o|--o{ alerts : groups
    alerts ||--o{ alert_events : cites
    events ||--o{ alert_events : supports
    incidents ||--o{ incident_events : includes
    events ||--o{ incident_events : links
    incidents ||--o{ evidence : holds
    users {
        int id PK
        string username UK
    }
    sessions {
        string key PK
        int user_id FK
    }
    attempts {
        int id PK
        string token UK
        int actor_id FK
    }
    imports {
        int id PK
        string fingerprint UK
    }
    events {
        int id PK
        string fingerprint UK
        int batch FK
    }
    alerts {
        int id PK
        string fingerprint UK
        int incident_id FK
    }
    incidents {
        int id PK
        json data
    }
    alert_events {
        int alert_id PK,FK
        int event_id PK,FK
    }
    incident_events {
        int incident_id PK,FK
        int event_id PK,FK
    }
    evidence {
        int id PK
        int incident_id FK
        string blob UK
    }
```

يعرض المخطط أعمدة الهوية والربط فقط. راجع [نماذج SQLAlchemy](../../backend/db.py). الرمز `o|` في جهة القضية يسمح بتنبيه غير مسند. المفتاح المركّب في كل جدول وصل يحفظ فرادة الزوج. كل محاولة تنتمي إلى مستخدم. تقارن بصمتها ببصمة المصدر منطقيًا، وقد تفشل قبل إنشاء أي مصدر. لا يوجد مفتاح أجنبي بينهما.

**بقية الجداول العشرة** مستقلة عن علاقات FK أعلاه. تربطها الدوال ومفاتيح JSON.

| الجداول | كيف تُستخدم | موضع القراءة |
| --- | --- | --- |
| `rules`، `indicators`، `assets` | كتالوج قواعد وقيم مرجعية ومضيفون متوقعون. يحتفظ التنبيه بمعرّف القاعدة وإصدارها | [correlate](../../backend/pipeline.py) |
| `hunts`، `reports`، `lab` | معايير البحث وروابط القضايا، مصادر اللقطة، بطاقات ذات معروضات مرتبطة | [promote وreport](../../backend/operations.py)، [attach_exercises](../../backend/lab.py) |
| `network`، `files`، `reviews` | نتائج تحليل وملخصات لمعلومات مبلّغ عنها، مع الفصل عن ملفات الخزنة | [upload وreview](../../backend/operations.py) |
| `audit` | تسجيل عمليات بربط كل بصمة بالبصمة السابقة | [audit وcheck_audit](../../backend/db.py) |

## خريطة الدوال وأسئلة تتبعها

| نقطة التوقف | ما تراه في الكود | ما يختبر الفكرة |
| --- | --- | --- |
| [lifespan وperimeter](../../backend/main.py) | تنفيذ الترحيلات، تهيئة القواعد، تعافي المهام، إدارة القفل وإيقاف عامل الطابور | [إعادة فتح المختبر](../../tests/test_import_jobs.py) |
| [route وgo](../../frontend/src/pages.ts)، [List](../../frontend/src/views.tsx) | تحويل الجزء بعد `#` إلى صفحة ومعايير ثم بناء قائمة النتائج | [حالات الواجهة](../../frontend/e2e/console.spec.ts) |
| [Editor](../../frontend/src/forms.tsx)، [sendLog وwatchImport](../../frontend/src/importer.ts) | الرفع منفصل عن مراحل المعالجة. يعيد المتصفح المحاولة عند تعذر قراءة الحالة | [اختبارات مراقبة المهمة](../../frontend/src/importer.test.ts) |
| [submit وexecute وrecover](../../backend/jobs.py) | ملف خاص، تسجيل المحاولة، فحص الصلاحية عند التشغيل، تنفيذ ذري للنتيجة ومراجعة الحالة عند الانقطاع | [انقطاع العملية](../../tests/test_import_process.py)، [فشل التثبيت](../../tests/test_import_commit_failures.py) |
| [parse و_record](../../backend/parsers.py) | توحيد الوقت والحقول وإنتاج سجل مع بصمة. الخطأ في سطر لا يعني رفض بقية الأسطر | [اختبارات الصيغ](../../tests/test_parsers.py) |
| [ingest وcorrelate و_enrich](../../backend/pipeline.py) | فرز الأحداث الجديدة، اختيار سياق محدود، حفظ الدعم الإضافي دون محو قرار المحلل | [وصول متأخر](../../tests/test_late_events.py) |
| [detect وemit الداخلية](../../backend/engine.py) | ترتيب الأحداث حسب وقت الوقوع ثم المعرّف. فصل معرّفات الأحداث الداعمة عن هوية التنبيه | [حدود النوافذ](../../tests/test_engine.py) |
| [search وoverview](../../backend/search.py)، [visible](../../backend/access.py) | تطبيق مجال الرؤية على الاستعلام قبل العد أو اختيار الصفحة. تخصيص ٢٤ فترة زمنية للرسم | [العد](../../tests/test_search_totals.py)، [عرض القضايا](../../tests/test_case_access.py) |
| [promote وlink وreport](../../backend/operations.py) | إعادة تقييم الاختيار داخل البحث، جمع الروابط، تدوين لقطة بقائمة مصادر | [التدفقات المتكاملة](../../tests/test_professional.py) |
| [pcap وstatic](../../backend/analysis.py)، [Streams](../../backend/tcp.py) | خصائص ملفات وبيانات وصفية للتدفقات. تقييد الاستنتاج عند نقص السياق | [اختبارات التحليل](../../tests/test_pro_analysis.py) |
| [custody وmanifest](../../backend/operations.py)، [inspect](../../backend/seal.py) | فصل سجل الحيازة عن توقيع إيصال كامل خارج الخدمة | [اختبارات الإيصال](../../tests/test_signatures.py) |
| [preview وsafeguard](../../backend/retention.py)، [snapshot](../../backend/backup.py)، [نسخة PostgreSQL](../../backend/pg_backup.py) | أهلية النتائج المشتقة، إنشاء نقطة استرجاع، واستبعاد الجلسات من النسخ التشغيلية | [الاحتفاظ](../../tests/test_retention.py)، [مهام معلقة](../../tests/test_pending_backup.py) |

## ثلاثة أسئلة هندسية بعد القراءة

1. لماذا تتغيّر `attempts` عند إعادة الاستيراد بينما يظل عدد `events` ثابتًا؟ فرّق بين سجل عملية قام بها المستخدم وهوية المعلومة التي أرسلها.
2. إذا سجل تنبيهٌ دعمًا إضافيًا، فأي الصفوف تتغير؟ راجع `_enrich` وقارن مجموعة الدعم التراكمية بآخر مجموعة مطابقة، ثم راجع `newer_evidence` لتفسير بقاء التقرير القديم كما هو.
3. ماذا تضيف الترحيلات؟ قارِن [الأساس](../../migrations/versions/001.py) مع [فهرس الدفعة](../../migrations/versions/002.py) ثم [جدول المحاولات](../../migrations/versions/003.py). صِف أثر كل تغيير على وظيفة واحدة.

<!-- english -->

## Code walkthrough | Follow one import

Start at the repository root. Keep [the six SSH lines](../../sample-data/log-ssh.txt) and [the captured result](../../benchmarks/stable/portfolio.json) side by side. The numbers in the result are local database IDs. The same demonstration in a different database can allocate different IDs.

### 1. From a file picker to a transaction

- In [pages.ts](../../frontend/src/pages.ts), `route` maps a hash to a known page and URL parameters. [views.tsx](../../frontend/src/views.tsx) assembles search filters. The `Editor` in [forms.tsx](../../frontend/src/forms.tsx) starts a multipart request to `/api/v1/ingest/jobs?format=ssh`. [sendLog](../../frontend/src/importer.ts) adds a request token and monitors the accepted job by its numeric ID. The [in-process demo](../../scripts/portfolio_check.py) uses the synchronous `/api/v1/ingest` endpoint.
- [lib.ts](../../frontend/src/lib.ts) handles requests, response errors and expired sessions. The server's same-origin session cookie travels with the request.
- In [main.py](../../backend/main.py), read `perimeter`, `principal` and `queue_import`, then [Manager.submit and execute](../../backend/jobs.py). The middleware checks the request envelope. [auth.current and authorize](../../backend/auth.py) resolve the ticket and enforce server permissions.
- Follow [db.session](../../backend/db.py) to see where commit, rollback and cleanup of pending evidence files occur. The writer lock serializes mutations within one application process only.

### 2. From raw lines to distinct events

[parsers.parse](../../backend/parsers.py) bounds inputs. Trace a failed SSH record through `_line` and `_record`. Notice UTC conversion, selected secret filtering, normalized host, username, source IP and the fingerprint. An input event ID can differ from the integer primary key.

[pipeline.ingest](../../backend/pipeline.py) computes the source SHA-256, deduplicates records, creates or reuses an import record, and inserts new events in batches. Timing fields are returned alongside accepted, rejected and duplicate counts. The second identical upload in the example produces zero new alerts because there are no new rows.

### 3. From events to findings

Read `pipeline.correlate` and then [engine.detect](../../backend/engine.py). Identify the database selection limit before reading the Python loop. In the loop, the group key combines host, client address and username. A timestamp-ordered queue makes the five-minute threshold and the following ten-minute success check inspectable.

The nested `emit` function retains event IDs and a readable reason. Its identity includes rule ID, rule version and trigger fingerprint. The pipeline stores each finding as an Alert plus rows in the `alert_events` table. Follow grouped observations with the [detection tests](../../tests/test_engine.py).

### 4. From overlapping findings to a case

In [operations.link](../../backend/operations.py), the first alert contributes five event references and the second contributes four. Their union contains six. Notice both the foreign-key relationships and the timeline entries. Alert updates preserve owner, priority and status history. Case edits record notes and decisions.

An evidence attachment follows `upload` → `custody` → `verify`. The payload lives outside SQL under a generated name. A saved incident report contains evidence references and digests. [search.clean and render](../../backend/search.py) strip selected nested fields and encode the chosen file format. Exported text can still be sensitive.

### 5. Other paths worth tracing

| Start here | Trace | Question to answer from the code |
| --- | --- | --- |
| [dashboard.tsx](../../frontend/src/dashboard.tsx) | `search.overview` → series, sources and severity | Which metrics use the selected time window? |
| [search.py](../../backend/search.py) | `search` → allowed fields → SQLAlchemy expressions | How does `host:lab-gateway` differ from free text? |
| [analysis.py](../../backend/analysis.py) | `pcap` → `_frame` → `_metadata` | Why are payloads and DNS names absent? |
| [yara_worker.py](../../backend/yara_worker.py) | `scan` → grammar validation → native compiler | What happens when the syntax or resource limit is exceeded? |
| [intelligence.py](../../backend/intelligence.py) | `stix_observables` and `spikes` | Why do imported STIX observables begin inactive, and what makes a count worth reviewing? |
| [lab.py](../../backend/lab.py) | `generate` → `seed` → real import and case operations | What do a fixed anchor and seed reproduce? |
| [cli.py](../../backend/cli.py) | `save`, `recover` → [backup.py](../../backend/backup.py) | Which files belong to an offline SQLite snapshot? |
| [portfolio_check.py](../../scripts/portfolio_check.py) | Fresh workspace → authenticated requests → receipt comparison | Which assertion would detect a broken event link? |

Run `uv run --frozen python -m scripts.portfolio_check` to repeat the path without writing to the configured analyst database.

### Trace a retry and a case

Compare the [browser job monitor](../../frontend/src/importer.ts) and [worker](../../backend/jobs.py) with the synchronous [imports.run](../../backend/imports.py). Find the commit before parsing, the commit with audit and the rollback. Pause at the callback in a test to see why a second request can observe progress. Follow [operations.promote](../../backend/operations.py) to the selected-ID query in [search.py](../../backend/search.py). Compare the copy of saved criteria to the mutable time window. Finish by tracing [the manifest verifier](../../scripts/verify_evidence.py) without starting the API.
