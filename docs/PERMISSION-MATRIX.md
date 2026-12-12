# Workspace roles and case access · صلاحيات القضايا

## Use the console

Create individual accounts under **Users** as an administrator. From a case, open **Your case access** and **Manage access**. Enter the exact account names, separate members with commas, review the entire list, then save. A transfer can end your own access immediately. Test the new account in a separate browser session. Keep a working administrator account for recovery.

لإدارة الوصول، أنشئ حساباً مستقلاً لكل شخص من صفحة المستخدمين. افتح الحادثة ثم **صلاحياتك في الحادثة** و**إدارة الوصول**. اكتب أسماء الحسابات المفعّلة بدقة وافصل الأسماء بفواصل. يشمل الحفظ كامل القائمة. قد ينتهي وصولك فور نقل الإدارة. جرّب الحساب الجديد في جلسة أخرى، واحتفظ بحساب مدير نظام مفعّل للاستعادة.

| Grant | Authority within the case |
|---|---|
| Administrator | Reads and changes every case, including old cases. Assigns managers, grants and revokes membership, and can return a case to administrator-only access. |
| Manager | The creator receives this grant automatically. Manages the entire membership and may transfer management while holding case-write permission. |
| Editor | May edit records and links within the capabilities of the workspace role. |
| Reader | Reads the case and permitted linked material. A report-writer may save a snapshot of material they can read. |
| No grant | No case detail, timeline, related alert, evidence, exercise or case-derived report. |

The existing **owner** field assigns work. A case manager controls access independently. An evidence transfer changes its recorded custodian only. The server stores grants by numeric account ID. Only administrators and authorized managers receive the membership list. The administrator's audit log records changes with the previous and replacement account IDs and grants. Role changes invalidate current sessions. Disabling an account blocks use, while its stored grants remain for possible reactivation. Review grants before re-enabling users or assigning a more capable role.

مدير النظام يرى كل القضايا. يدير منشئ القضية عضويتها، ويمكنه نقل الإدارة. تمنح عضوية المحرر حق التعديل بحدود الدور الوظيفي. يقرأ القارئ ما يسمح به دوره ويمكنه إصدار تقرير عند امتلاكه صلاحية التقارير. لا تمنح خانة المسؤول عن العمل أو نقل الحيازة أي صلاحية. يؤدي تغيير الدور أو تعطيل الحساب إلى إنهاء جلساته. راجع عضوية الحساب قبل إعادة تفعيله أو توسيع دوره.

## Role ceiling

| Workspace role | Authorized actions beyond own session and password |
|---|---|
| Administrator | All supported actions, account administration, rule import, training seed, holds and manual retention. |
| SOC Analyst | Import logs, rescan, edit alerts and cases, hunts, assets, reports, PCAP, files and configuration reviews. Can read permitted evidence. |
| Incident Responder | Cases, alerts, rescans, hunts, evidence, reports and reviews. |
| Digital Forensics Analyst | Evidence, files, captures and reports. Case editor grants permit evidence actions, including their automatic timeline entries. |
| Threat Intelligence Analyst | Indicators, hunts and reports. Can participate in a case as reader. |
| Viewer | Read-only. Evidence, files, captures, reports, exercise exhibits and automatic evidence entries in the timeline are withheld. |

Only administrators can read user, audit and raw import collections. Administrators and SOC Analysts can read the workspace attempts ledger. A live job, progress, cancellation and retry require the submitting account and import rights. Promotion of hunt results requires hunt and case write privileges. Role denials return HTTP 403. A missing or disallowed case-bound identifier normally returns 404. Searches, pagination totals, dashboard counts, exports and linked event lookups apply the access filter before returning results. A batch with an inaccessible alert rolls back.

## Boundaries of a trusted workspace

* Observations and raw logs, assets, unassigned alerts, saved hunts, indicators, rules and reviews are shared. Case assignment restricts the alert from then on. Its original observations remain shared and may support other cases. Asset, hunt and event backlinks only identify cases and alerts readable by the current account.
* PCAP and file analyses are workspace resources available to non-viewers. Uploading a private exhibit on those pages creates an independent shared analysis. Use **Evidence** for case-specific intake. Avoid copying case details into shared notes, titles or logs. A case reader can read free text within that case.
* Each evidence intake belongs to one case. To document the same authorized material in two cases, intake a separate verified copy in each case and record the source and hand-off. The bytes can have the same digest. The two evidence IDs, storage objects, custody histories, signatures and grants are independent. The HTTP API offers case-checked manifests and signature status. It has no raw vault-file download. Keep original bytes separately for independent verification.
* A background import works on shared observations. The worker rechecks account status and import rights at execution. Its result contains processing counts and replay limits. The correlation service may automatically append supporting observations to a private case without giving the submitting account access. User-requested case operations run synchronously under the single writer.
* An administrator or a trusted local operator with database, CLI, backup or OS file privileges can inspect or change local records outside ordinary role checks. Protect data, backups and exports at the OS level and keep signing keys separately. This model assumes one trusted local workspace. Use independent storage and deployments for mutually untrusted parties.

تبقى الأحداث الخام والأجهزة وعمليات البحث والتنبيهات غير المربوطة موارد مشتركة. تحجب المنصة روابط القضايا والتنبيهات غير المتاحة. يرتبط كل دليل بقضية واحدة. لاستخدام المادة ذاتها في قضيتين، استلم نسختين مصرحاً بهما بسجلّي حيازة مستقلين. صفحات تحليل الملفات والشبكة مشتركة لغير المشاهدين، فاحفظ المادة الخاصة في صفحة الأدلة. تبقى النسخ التي سبق تنزيلها خارج تحكم التطبيق. يستطيع مشغّل الجهاز الموثوق الوصول مباشرة إلى قاعدة البيانات والملفات والنسخ الاحتياطية.

## Snapshot and upgrade policy

Direct links, saved reports, exports and custody manifest requests are authorized on each request. Targeted case, evidence and alert snapshots require access to their sources now. Collection snapshots, the overview and rule statistics conservatively require access to **all cases in the author's visible scope when saved**, including counted records outside a page. Alert aggregates also check for formerly unassigned alerts subsequently assigned to inaccessible cases. This can hide a whole aggregate even when some items remain readable. Generate a fresh snapshot of the current visible scope. The old content remains fixed. Report details compute a separate `newer_evidence` flag for the included sources. Prior downloads or already displayed information cannot be recalled.

The upgrade uses the existing JSON/JSONB columns. Cases without grants are initially accessible to administrators only. Assign an enabled manager and members after reviewing each legacy case. Old snapshots lacking recorded source checks remain administrator-only. An authorized user can create a new snapshot. Restore prior backups into a separate directory using the matching application version, then recheck permissions before giving anyone access. Earlier versions used workspace-wide visibility.

بعد الترقية تقتصر القضايا القديمة على مديري النظام حتى يحددوا مديراً وأعضاء لكل قضية. تبقى التقارير القديمة التي لا توثّق حدود مصادرها متاحة للإدارة فقط. يتحقق الخادم من الوصول الحالي عند كل قراءة وتصدير. تتطلب التقارير المجمّعة حق الوصول إلى كامل نطاق القضايا المتاحة لكاتب التقرير لحظة إنشائه. بعد سحب الصلاحية قد تحتاج إلى تقرير جديد بنطاق أضيق. لا تغيّر الأدلة اللاحقة التقرير المحفوظ.

## API example

Read `GET /api/v1/incidents/7` as its manager. The `access` object supplies the current list. Replace it in one `PATCH /api/v1/incidents/7/access` request with these fields.

```json
{"manager":"coordinator","editors":["responder"],"readers":["reviewer"]}
```

Each enabled username may appear once, with up to 100 readers and 100 editors. The manager needs incident-write rights. Editors need case or evidence write rights. Only an administrator may set `manager` to `null` with both lists empty. The standard case update endpoint never changes membership. Use `GET /api/v1/events?incident_id=7` or `?alert_id=2` to retrieve only the caller's authorized links.

See the [role definitions](../backend/auth.py), [case policy](../backend/access.py), [multi-account SQLite tests](../tests/test_case_access.py) and [PostgreSQL exercise](../scripts/postgres_smoke.py).
