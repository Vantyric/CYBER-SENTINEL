# Troubleshooting · حل المشكلات

| Symptom | Check | الإجراء |
|---|---|---|
| Page cannot open | Start the app and leave its terminal open. Match the printed port and http scheme. Check /api/v1/health. A GitHub download does not run a server. | شغّل البرنامج محليًا واترك الطرفية مفتوحة. طابق المنفذ واستخدم http على الجهاز نفسه. |
| Installation stops | Confirm Node 24, npm, uv, Python 3.13 and package registry access. Rebuild with --install. Keep the lock files intact. | تحقق من الأدوات والاتصال وأعد التثبيت مع ملفات القفل. |
| Existing folder refused | Enter the exact folder previously created by the wizard. For a CLI database or restored snapshot use SENTINEL_DATA and the CLI. | لا تستبدل قاعدة قديمة. استخدم أداة الأوامر للنسخ المستعادة. |
| Sign-in fails | Check the selected folder, keyboard layout, current passphrase and cookie settings. Pause a minute after rate limiting. No shared recovery password exists. | تأكد من المجلد واللغة وانتظر دقيقة بعد تكرار المحاولة. |
| Missing row or report | Clear chips, check occurrence versus creation time, case membership, source grants and current role. | امسح المرشحات وراجع الصلاحية والزمن. |
| Import appears stalled | Read Settings → Import history. Let the previous writer finish. Confirm a terminal state before replay. Never edit the spool. | راجع سجل الاستيراد وحالة المهمة قبل تكرار الطلب. |
| Capture or rule rejected | Check the supported profile and size, then try the harmless training fixture. A failed worker is inconclusive. | افحص الصيغة والحجم واختبر عينة التدريب. |
| Backup refused | Finish pending jobs. Verify free space, vault digests, snapshot location and a new destination. Keep originals. | أكمل المهام وراجع المساحة والبصمات ولا تستبدل الأصل. |
| Wrong exercise progress | Self-checks belong to this browser and origin. Uncheck a lesson or use a separate browser profile. | علامات التقدم محلية للمتصفح ويمكن إزالتها بإلغاء التحديد. |

For reproducible errors [open an issue](https://github.com/Vantyric/CYBER-SENTINEL/issues/new/choose) using the release, operating system, request ID, synthetic fixture and expected result. For private reports see [SECURITY](../SECURITY.md). Never attach accounts, credentials, real captures or operational logs.
