# مصفوفة المهارات والتجارب

تربط هذه المصفوفة [تمارين البرمجة](LEARNING-GUIDE.md) و[بنك المقابلة](INTERVIEW-GUIDE.md) بالتنفيذ. الروابط تحدد أين تبدأ المراجعة. اكتمال التمرين يتطلب أن تعرض شيفرتك ونتيجتك وتستطيع تفسيرها. لا تمثل المصفوفة حكمًا على خبرة صاحب المشروع الشخصية.

| المهارة | الملف والدالة أو الكائن | تجربة قابلة للمراجعة | التمارين | أسئلة مرتبطة |
| --- | --- | --- | --- | --- |
| قراءة JSON والمجموعات والتوقيت | [portfolio_check.exercise](../../scripts/portfolio_check.py) | [قارن دعم القاعدتين بالقضية](../../benchmarks/stable/portfolio.json) | E01–E05 | Q025، Q035، Q091 |
| التطبيع واختيار الحقول | [parse و_record و_time](../../backend/parsers.py) | [اختبر الصيغ والأسبقية](../../tests/test_parsers.py) | E06–E10 | Q011–Q020 |
| الترتيب والحدود الزمنية | [detect](../../backend/engine.py) | [قارن النوافذ](../../tests/test_engine.py) و[التعادل](../../tests/test_pro_analysis.py) | E11–E14 | Q031–Q040 |
| ربط الدفعات المتأخرة | [correlate و_enrich](../../backend/pipeline.py) | [اقرأ السجل التراكمي](../../tests/test_late_events.py) | E15 | Q041–Q045 |
| تصميم معالجة الملف | [ingest](../../backend/main.py)، [run](../../backend/imports.py) و[ingest](../../backend/pipeline.py) | [راجع المقبول والمكرر والمرفوض](../../tests/test_api.py) | E16–E17 | Q001–Q010، Q021–Q022 |
| العمل الخلفي والتعافي | [Manager.submit وexecute وrecover](../../backend/jobs.py) | [اختبر دورة العمل](../../tests/test_import_jobs.py) و[حدود التثبيت](../../tests/test_import_commit_failures.py) | E18–E20 | Q023–Q030 |
| SQL والصفحات | [search وoverview](../../backend/search.py) | [قارن العد بالقراءات](../../tests/test_search_totals.py) | E21–E22 | Q046–Q049 |
| النمذجة العلائقية | [Link وCaseEvent](../../backend/db.py) و[link](../../backend/operations.py) | [فسّر الفرق بين مجموع الروابط والاتحاد](../../scripts/portfolio_check.py) | E23 | Q007–Q009، Q067 |
| البحث المحفوظ والقضية | [promote وvalidate_state](../../backend/operations.py) | [اربط النتائج المراجعة](../../tests/test_professional.py) | E24–E25 | Q066–Q068 |
| التحقق من النسخة والحيازة | [manifest وcustody](../../backend/operations.py)، [verify](../../scripts/verify_evidence.py) و[inspect](../../backend/seal.py) | [ميّز الإيصال عن التوقيع](../../tests/test_signatures.py) | E26–E28 | Q071–Q079 |
| نطاق التقرير وطبقة العرض | [sources وvisible وpresent](../../backend/access.py)، [clean](../../backend/search.py) | [فسّر النطاق](../../tests/test_case_access.py) و[تغيّر المصدر](../../tests/test_replay_scope.py) | E29–E30 | Q061–Q065، Q069–Q070 |
| قراءة خصائص ملف | [static](../../backend/analysis.py) و[validate](../../backend/yara_worker.py) | [اختبر المقاييس وحدودها](../../tests/test_analysis.py) | E31–E32 | Q051–Q055 |
| التحليل الشبكي غير المتصل | [demo_pcap وpcap](../../backend/analysis.py)، [Streams](../../backend/tcp.py) | [قارن المدة والحزم](../../tests/test_analysis.py) | E33–E34 | Q056–Q058 |
| تمثيل المعلومات المرجعية | [stix_bundle وstix_observables](../../backend/intelligence.py) | [قارن القيم قبل التحويل وبعده](../../tests/test_pro_analysis.py) | E35 | Q059–Q060 |
| TypeScript وتوطين التشخيص | [fmt وquery](../../frontend/src/lib.ts)، [importMessage](../../frontend/src/importMessages.ts) | [اختبارات النصوص](../../frontend/src/importMessages.test.ts) و[القيم](../../frontend/src/lib.test.ts) | E36–E38 | Q081–Q086 |
| دورة المتابعة والموقتات | [watchImport وimportFinished](../../frontend/src/importer.ts) | [تحقق من التوقف والاستئناف](../../frontend/src/importer.test.ts) | E39–E40 | Q025–Q027 |
| تصميم تعليم ثنائي اللغة | [card وLESSONS](../../backend/training.py)، [populate](../../backend/lab.py) | [افحص بنية المنهج](../../tests/test_training.py) | E41–E42 | Q087–Q089 |
| React والإتاحة | [List وPalette وfilterLessons](../../frontend/src/views.tsx) | [اختبر العرض](../../frontend/src/records.test.tsx) و[لوحة المفاتيح](../../frontend/e2e/console.spec.ts) | E43–E45 | Q081–Q090 |
| الاستعادة بعد توقف الخدمة | [snapshot وrestore](../../backend/backup.py)، [نسخ PostgreSQL](../../backend/pg_backup.py)، [safeguard](../../backend/retention.py) | [راجع جرد الاسترجاع](../../tests/test_recovery_pro.py) و[حالات الانتظار](../../tests/test_pending_backup.py) | E46–E47 | Q080، Q097–Q100 |
| تحليل العينات والأداء | [summary](../../scripts/benchmark_pro.py)، [run](../../scripts/benchmark.py)، [spikes](../../backend/intelligence.py) | [راجع المنهج قبل طرح رقم](../PERFORMANCE-BENCHMARK.md) | E48–E49 | Q050، Q093–Q096 |
| عرض هندسي قابل للتكرار | [exercise وcheck](../../scripts/portfolio_check.py) | [قدم السيناريو الهندسي](DEMO-WALKTHROUGH.md) مع [سجل الفحوص](../TEST-RESULTS.md) | E50 | Q091–Q092، Q100 |

سجّل كل تجربة تحت أربعة عناوين قصيرة هي التوقع، والتغيير، وما قِيس، وما بقي مجهولًا. أضف رقم الالتزام وأمر التشغيل حتى يتمكن مراجع آخر من إعادة التجربة.

<!-- english -->

## Skills matrix

This table maps implementation evidence to practical exercises. It records what can be inspected in the project. Personal proficiency depends on being able to reproduce, explain and extend the behavior.

| Area | Implementation | Evidence to inspect | Demonstrate understanding |
| --- | --- | --- | --- |
| Python data normalization | [parsers.parse and _record](../../backend/parsers.py) | [Format and rejection tests](../../tests/test_parsers.py) | Add a field alias with a precedence test. |
| Detection engineering | [engine.detect and sigma](../../backend/engine.py) | [Threshold and malformed rule tests](../../tests/test_engine.py) | Explain the effect of a one-second boundary change. |
| Threat intelligence | [operations.indicator](../../backend/operations.py) and [engine._index](../../backend/engine.py) | [Indicator tests](../../tests/test_engine.py) | Compare an expiry at evaluation time with an active indicator. |
| Relational modeling | [Event, Alert, Link, CaseEvent](../../backend/db.py) | [Six-event replay](../../benchmarks/stable/portfolio.json) | Draw both alert-to-event and incident-to-event joins. |
| API design | [FastAPI handlers](../../backend/main.py) | [API integration suite](../../tests/test_api.py) | Follow a malformed upload and explain its response. |
| Access control | [auth.current and authorize](../../backend/auth.py) | [Role tests](../../tests/test_api.py) | Describe the distinction between a role and membership on one case. |
| Case management | [operations.link, change and report](../../backend/operations.py) | [Interview exercise](../../scripts/portfolio_check.py) | Find three shared event IDs and explain the union. |
| Evidence integrity | [operations.custody and verify](../../backend/operations.py) | [Chain and snapshot tests](../../tests/test_api.py) | Explain what a storage administrator could rewrite. |
| Network forensics | [analysis.pcap](../../backend/analysis.py) | [Capture parsing and privacy tests](../../tests/test_analysis.py) | Reconcile captured bytes with the rate and duration. |
| Static inspection | [analysis.static](../../backend/analysis.py) and [worker](../../backend/yara_worker.py) | [Rule restriction tests](../../tests/test_analysis.py) | Explain a positive literal match and one false inference to avoid. |
| Search and reporting | [search, clean and render](../../backend/search.py) | [Import and export tests](../../tests/test_api.py) | Contrast the time filters and inspect residual private fields. |
| React and TypeScript | [Console components](../../frontend/src/views.tsx) and [helpers](../../frontend/src/lib.ts) | [Vitest cases](../../frontend/src/lib.test.ts) | Preserve an Arabic search value containing an ampersand. |
| Accessibility and localization | [Application shell](../../frontend/src/main.tsx) | [Playwright and axe cases](../../frontend/e2e/console.spec.ts) | Open a command dialog by keyboard and check focus in RTL. |
| Measurement | [Benchmark implementation](../../scripts/benchmark.py) | [Raw latency samples](../../benchmarks/performance.json) | Compute a nearest-rank percentile and state the workload. |
| Recovery and delivery | [SQLite snapshot](../../backend/backup.py) and [CI definition](../../.github/workflows/ci.yml) | [Restore exercise](../../tests/test_api.py), [test results](../TEST-RESULTS.md) | Separate a source checkout from a private runtime backup. |

A linked test file describes an available check. Consult the execution record for actual outcomes, operating systems and remaining gaps.
