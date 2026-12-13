# Training checkpoints · مراجعة تطبيقية للتمارين

Use this worksheet alongside the [30 bilingual investigations](TRAINING-LAB.md). The numbers below follow the lab cards. Each adds a new review question. Start with a separate synthetic workspace. Keep any notes private and use a fresh seed when the card expects the initial state. The lab contains no real incident evidence.

استخدم بطاقة التمرين أولًا ثم أجب عن سؤال المراجعة هنا قبل كشف الإجابة. احتفظ بالملاحظات خارج مستودع المشروع. اعمل في مساحة تدريب اصطناعية منفصلة واستخدم مختبرًا جديدًا للبطاقات التي تفترض الحالة الأصلية.

## Learning order · ترتيب الدراسة

| Stage | Cards | Practice |
|---|---|---|
| Beginner · مبتدئ | 1–5, 7, 8, 16, 28 | Read records, establish time and identify the source · قراءة السجلات وتحديد الوقت والمصدر |
| Intermediate · متوسط | 6, 9–13, 15, 17–20, 22, 25, 27, 29, 30 | Compare findings, preserve references and explain analyst decisions · مقارنة النتائج وحفظ المراجع وتعليل القرارات |
| Advanced · متقدم | 14, 21, 23, 24, 26 | Check late data, access, trust, replay and recovery · اختبار التأخير والوصول والثقة والإعادة والاستعادة |

**Self-check.** Award one point for each item below. Mark evidence missing when you cannot reproduce it. Repeat that part before moving on. A score of 3/3 is a personal practice goal. This worksheet has no automatic grading, professional certification or field experience credit.

**التقييم الذاتي.** احسب نقطة لكل بند. إذا تعذّرت إعادة التحقق من نتيجة، سجّل النقص وكرّر الجزء المعني. الحصول على ثلاث نقاط هدف للتدرّب الشخصي ولا يمنح اعتمادًا مهنيًا.

- [ ] Save the observation requested under **Evidence** with the relevant identifiers or time. سجّل المشاهدة المطلوبة مع المعرّفات أو الوقت.
- [ ] Explain your answer in your own words and compare with the folded review. علّل الإجابة بأسلوبك ثم قارنها بالمراجعة المطوية.
- [ ] State one uncertainty, name an independent check and record the outcome or why it remains unavailable. اذكر نقطة غامضة وتحققًا مستقلًا والنتيجة أو سبب تعذّرها.

After comparing your work, the optional in-app checkbox saves only the lesson number for that browser and site, shared by its local accounts. Uncheck to clear. Your detailed score stays in your private notes.

بعد المقارنة يمكنك التأشير على التمرين داخل التطبيق. يحفظ المتصفح رقم التمرين فقط لهذا الموقع، وتشترك الحسابات المحلية فيه. أزل العلامة لمسح الرقم. احتفظ بدرجتك التفصيلية في ملاحظاتك الخاصة.

For each card use a small report with six fields. لكل بطاقة استخدم تقريرًا من ستة حقول.

| Card · البطاقة | Source and time · المصدر والوقت | Observation · المشاهدة | Explanation · التفسير | Limit and next check · القيد والتحقق التالي | Score · الدرجة |
|---|---|---|---|---|---|
| 01 | Linked events · سجلات مرتبطة | Five failures · خمس محاولات فاشلة | One group in four minutes · مجموعة واحدة خلال أربع دقائق | Confirm account activity · تحقّق من نشاط الحساب | … / 3 |

### 01 · Sign-in burst · محاولات دخول متقاربة

**Evidence** — List five IDs, the shared group and its elapsed time.

**الدليل** — اذكر الأرقام الخمسة والمجموعة المشتركة والفارق الزمني.

If the clock display moves from UTC to Baghdad time, does the interval change?

هل يغيّر عرض الوقت بتوقيت بغداد بدل UTC الفاصل بين المحاولات؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

No. Both endpoints move by the same three hours in this fixture. Subtract the original timestamps to get four minutes.

كلا. يتقدم الطرفان ثلاث ساعات في هذا المثال. فرق الوقتين الأصليين أربع دقائق.

</details>

### 02 · The next sign-in · الدخول التالي

**Evidence** — Identify the successful event and the three preceding IDs, then propose a confirmation step.

**الدليل** — حدّد حدث النجاح والأرقام الثلاثة السابقة واقترح خطوة للتأكيد.

How many of the linked failures in the first alert appear again in the second?

كم محاولة فاشلة من التنبيه الأول تظهر أيضًا في الثاني؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Three. Match the local event IDs. The success is a fourth link unique to the second alert.

ثلاث محاولات. طابق أرقام الأحداث المحلية. يضيف التنبيه الثاني رابطًا رابعًا لحدث النجاح.

</details>

### 03 · DNS in context · استعلامات DNS ضمن سياقها

**Evidence** — Cite both packet numbers, one source and destination pair and one missing fact.

**الدليل** — اذكر رقمي الحزمتين وزوجاً من المصدر والوجهة ومعلومة ناقصة.

Would a shared IP prove that the capture caused the alert?

هل يكفي تطابق عنوان IP لإثبات ارتباط سببي بين الالتقاط والتنبيه؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The two fixtures were generated separately. Ask for a common time range, host identity and independent process evidence.

أُنشئت العينتان بصورة منفصلة. اطلب فترة مشتركة وهوية الجهاز وسجلًا مستقلًا للعملية.

</details>

### 04 · Indicator review · مراجعة مؤشر

**Evidence** — Record the indicator source, confidence, event ID and a review decision.

**الدليل** — دوّن المصدر والثقة ورقم الحدث وقرار المراجعة.

Can the value 85 be read as an 85% chance that this event is harmful?

هل تعني القيمة ٨٥ احتمال ضرر نسبته ٨٥٪ لهذا الحدث؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

It describes the synthetic source’s confidence in the indicator. Estimating event risk would require separate labeled outcomes.

تصف ثقة المصدر الاصطناعي بالمؤشر. تقدير خطر الحدث يحتاج إلى نتائج مستقلة معروفة التصنيف.

</details>

### 05 · Policy drift · تغيّر السياسة

**Evidence** — Write a handoff with the host, time, owner and the missing approval.

**الدليل** — اكتب ملخصاً يذكر الجهاز والوقت والمسؤول والموافقة الناقصة.

Who should confirm the change window and what record should they supply?

من يؤكد نافذة التغيير، وما السجل الذي نطلبه؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Ask the asset owner for the approved change record, including hostname, authorized period and scope. An owner label alone is insufficient.

اطلب من مسؤول الأصل سجل الموافقة المتضمن اسم الجهاز والفترة والنطاق. اسم المسؤول وحده لا يكفي.

</details>

### 06 · Harmless marker · علامة تدريب آمنة

**Evidence** — Cite both digests and explain why the harmless samples differ.

**الدليل** — اذكر البصمتين وسبب اختلاف العينتين الآمنتين.

Would adding a newline preserve the two kinds of match?

ماذا يحدث لنوعي المطابقة إذا أُضيف سطر فارغ إلى نسخة من العينة؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The original literal can still occur in the copy. Hash the complete copy to see a different digest. Leave the original untouched.

يمكن أن يبقى النص المطابق في النسخة. احسب بصمة النسخة كاملة لملاحظة الاختلاف واترك الأصل دون تغيير.

</details>

### 07 · Verify a copy · التحقق من نسخة

**Evidence** — Record the digest, the new action and its time.

**الدليل** — سجّل البصمة والإجراء الجديد ووقته.

Which measurement should remain fixed after Verify?

ما القيمة التي ينبغي أن تثبت بعد تنفيذ التحقق؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The SHA-256 of the file bytes. The custody record now includes another action, so compare the chain separately.

بصمة SHA-256 لبايتات الملف. أضيف إجراء جديد إلى سجل الحيازة، لذا قارن السلسلة بصورة مستقلة.

</details>

### 08 · Missing telemetry · تأخر السجلات

**Evidence** — Cite the heartbeat, the threshold and an alternative explanation.

**الدليل** — اذكر الإشارة والعتبة وتفسيراً بديلاً.

What would you check before calling the host offline?

ماذا تراجع قبل القول إن الجهاز غير متصل؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Compare the expected reporting interval, collection delay and maintenance schedule. This workspace does not probe the host.

قارن مهلة الإرسال المتوقعة بتأخر الجمع وجدول الصيانة. لا يفحص المختبر اتصال الجهاز.

</details>

### 09 · One case, two signals · حادثة واحدة وإشارتان

**Evidence** — Identify both grouping keys, iris and the time difference.

**الدليل** — حدّد مفتاحي التجميع والحساب iris وفارق الوقت.

Does a match for three accounts imply three successful sign-ins?

هل يعني تطابق ثلاثة حسابات نجاح ثلاث عمليات دخول؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Separate failures by account from the single success for iris. A later account change still needs an actor record.

افصل محاولات الفشل لكل حساب عن النجاح الوحيد للحساب iris. يحتاج تعديل الحساب اللاحق إلى سجل يحدد المنفذ.

</details>

### 10 · Brief the reviewer · إحاطة المراجع

**Evidence** — Write a handoff with the distinct count, receipt digest and next check.

**الدليل** — اكتب إحاطة تتضمن العدد الفريد وبصمة الإيصال والخطوة التالية.

How would you explain the gap between nine and six in one line?

كيف تشرح الفرق بين تسعة وستة في سطر واحد؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Nine alert links reference six distinct events because three failed sign-ins support both findings.

تربط تسعة مراجع ستة أحداث فريدة لأن ثلاث محاولات فاشلة تدعم التنبيهين.

</details>

### 11 · An account in EVTX · تعديل حساب في EVTX

**Evidence** — List three CS-012 pairs and distinguish local IDs from the source record IDs.

**الدليل** — اذكر أزواج CS-012 الثلاثة وميّز الأرقام المحلية عن أرقام المصدر.

What survives if a different lab gives these rows different local IDs?

ما الذي يبقى صالحًا للمقارنة إذا اختلفت الأرقام المحلية في مختبر آخر؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Compare original file digest, source record IDs, account, IPv6 address and timestamps. Local IDs locate rows within a workspace.

قارن بصمة الملف وأرقام المصدر والحساب وعنوان IPv6 والأوقات. تحدد الأرقام المحلية الصفوف داخل مساحة واحدة.

</details>

### 12 · Partial EVTX intake · استيراد EVTX جزئي

**Evidence** — Report accepted, rejected and duplicate counts for each attempt and keep both IDs.

**الدليل** — سجّل المقبول والمرفوض والمكرر لكل محاولة واحتفظ برقمي المحاولتين.

How many new records should the second partial import add?

كم سجلًا جديدًا ينبغي أن يضيف الاستيراد الجزئي الثاني؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Zero. Two records are duplicates and two are still rejected. The second attempt must remain visible.

صفر. سجلان مكرران واثنان مرفوضان مجددًا. يجب أن تبقى المحاولة الثانية ظاهرة.

</details>

### 13 · A window across two batches · نافذة زمنية عبر دفعتين

**Evidence** — Show five links, two batch IDs and a 300-second interval.

**الدليل** — اعرض خمسة روابط ورقمي دفعتين وفارق 300 ثانية.

How can you show that the window includes its endpoint?

كيف تُثبت أن النافذة تشمل لحظة نهايتها؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Read the earliest and latest linked event times. They are 300 seconds apart and both are linked to the same alert.

قارن أول وآخر وقت وقوع في الروابط. الفاصل ٣٠٠ ثانية، والحدثان مرتبطان بالتنبيه نفسه.

</details>

### 14 · A nearer sign-in arrives late · وصول متأخر لدخول أقرب زمنياً

**Evidence** — Cite the unchanged alert ID, note, three linked IDs and latest pair.

**الدليل** — اذكر رقم التنبيه الثابت والملاحظة والأرقام الثلاثة والزوج الأخير.

Why can the latest pair contain only two of the three linked events?

لماذا يضم الزوج الأخير اثنين فقط من الأحداث الثلاثة المرتبطة؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The latest selection uses the nearer sign-in. The cumulative history preserves the previous supporting observation as well.

يستخدم الاختيار الأخير عملية الدخول الأقرب. يحتفظ السجل التراكمي أيضًا بالمشاهدة السابقة.

</details>

### 15 · Equal timestamps · تساوي الأوقات

**Evidence** — Show both IDs, equal timestamps and the rule that did match.

**الدليل** — اعرض الرقمين والوقتين المتساويين والقاعدة التي طابقت.

Could a larger local ID break the tie between occurrence times?

هل يحسم الرقم المحلي الأكبر تساوي وقتي الوقوع؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Local insertion order does not establish source chronology. Look for a more precise source clock.

ترتيب الإدخال المحلي لا يثبت التسلسل في المصدر. ابحث عن ساعة مصدر أدق.

</details>

### 16 · The same file twice · استيراد الملف مرتين

**Evidence** — Record two attempt IDs, the same file digest and the unchanged event count.

**الدليل** — دوّن رقمي المحاولتين وبصمة الملف المشتركة وعدد الأحداث الثابت.

Which number increases on replay despite zero new events?

ما العدد الذي يزداد عند إعادة الملف رغم عدم وجود أحداث جديدة؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The number of import attempts. Compare both attempt IDs and the identical input fingerprint.

عدد محاولات الاستيراد. قارن رقمي المحاولتين وبصمة المدخل المتطابقة.

</details>

### 17 · Recover a format error · معالجة خطأ في الصيغة

**Evidence** — Show the failed ID, retry reference and one stored training-retry event.

**الدليل** — اعرض رقم الفشل ومرجع الإعادة وحدث training-retry المخزن.

What changed between the failed attempt and the successful retry?

ماذا تغيّر بين المحاولة الفاشلة والإعادة الناجحة؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The selected parser changed from EVTX to JSONL while the bytes remained identical. Check the retry reference.

تغيّر المحلل من EVTX إلى JSONL وبقيت البايتات نفسها. راجع مرجع الإعادة.

</details>

### 18 · Promote a reviewed subset · إنشاء حادثة من نتائج مراجعة

**Evidence** — Record the query, hunt ID, case ID and the single event ID.

**الدليل** — دوّن الاستعلام ورقم البحث والحادثة والحدث الوحيد.

Will a later match automatically become a member of this case?

هل يُضاف تطابق لاحق تلقائيًا إلى هذه الحادثة؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The hunt can return a different result set on rerun. Only the selected event was promoted to this case.

قد تتغير نتائج البحث عند إعادته. أضيف إلى الحادثة الحدث المختار وحده.

</details>

### 19 · Analyst priority decision · قرار أولوية المحلل

**Evidence** — Quote the two severity fields and identify the review reason and actor.

**الدليل** — اذكر درجتي الخطورة وسبب المراجعة ومن أجراها.

Which severity should appear when quoting the source?

أي درجة خطورة تُذكر عند الاقتباس من المصدر؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Quote high for the source and medium for the analyst’s updated alert. Preserve the reason and actor separately.

اذكر الدرجة العالية للمصدر والمتوسطة للتنبيه بعد المراجعة. سجّل السبب والمراجع بصورة منفصلة.

</details>

### 20 · Reports at two times · تقريران في وقتين مختلفين

**Evidence** — Provide both report IDs, the new reference and the difference in evidence counts.

**الدليل** — اذكر رقمي التقريرين والمرجع الجديد وفارق عدد الأدلة.

Could an older report be correct even when newer evidence exists?

هل يبقى التقرير القديم صحيحًا بعد وصول دليل أحدث؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Yes, for its original snapshot. Cite both creation times and point to the newer report for the added receipt.

نعم، ضمن وقت إنشائه. اذكر وقتي الإنشاء وأحل إلى التقرير الأحدث للإيصال المضاف.

</details>

### 21 · A reader loses access · سحب وصول قارئ

**Evidence** — Record before and after visibility for both IDs and disable the temporary account.

**الدليل** — سجّل حالة ظهور الرقمين قبل السحب وبعده وعطّل الحساب المؤقت.

What does revoking the reader fail to recall?

ما الذي لا يمكن استرجاعه بسحب إذن القراءة؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

A previously downloaded copy can remain with the reader. Test fresh requests and record the shared-event boundary.

قد تبقى نسخة منزّلة لدى القارئ. اختبر طلبات جديدة وسجّل بقاء الأحداث المشتركة.

</details>

### 22 · Custody handoff · تسليم الحيازة

**Evidence** — Record both chain heads, the same digest and the actor who entered the transfer.

**الدليل** — سجّل رأسي السلسلة والبصمة المشتركة ومن سجّل التسليم.

Does typing a new custodian grant that person a login?

هل يمنح إدخال اسم حائز جديد حساب دخول لهذا الشخص؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Custody records document responsibility. Check account privileges and case membership separately.

تسجّل الحيازة المسؤولية. تحقّق من صلاحيات الحساب وعضوية الحادثة بصورة مستقلة.

</details>

### 23 · Independent signature check · تحقق مستقل من توقيع

**Evidence** — Record the key fingerprint and both statuses. Keep all training keys outside Git.

**الدليل** — سجّل بصمة المفتاح والحالتين وأبقِ مفاتيح التدريب خارج Git.

Can a valid signature establish that this is the most recent receipt?

هل يثبت التوقيع الصحيح أن الإيصال هو الأحدث؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Obtain an independently trusted latest checkpoint, compare its checksum and verify the approved public key fingerprint.

احصل على أحدث نقطة تحقق من مصدر موثوق مستقل وقارن بصمتها وتحقق من بصمة المفتاح العام المعتمد.

</details>

### 24 · Replay coverage · حدود تغطية إعادة الفحص

**Evidence** — Give the selection count, limit, truncation state and unchanged alert ID.

**الدليل** — اذكر حجم الاختيار وحدّه وحالة الاقتطاع ورقم التنبيه الثابت.

Does zero new alerts mean every historical row was reconsidered?

هل يعني غياب التنبيهات الجديدة أن كل السجلات التاريخية خضعت لإعادة الفحص؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Compare selected count, current limit, total events and truncation flag. Known findings can be deduplicated.

قارن عدد المختار والحد الحالي وإجمالي الأحداث وعلامة الاقتطاع. قد يمنع النظام تكرار نتائج معروفة.

</details>

### 25 · Place a retention hold · وضع حجز احتفاظ

**Evidence** — Show the result ID, file size and held status in a second preview.

**الدليل** — اعرض رقم النتيجة وحجم الملف وحالة الحجز في معاينة ثانية.

How much storage did the second preview free?

كم مساحة حررت المعاينة الثانية؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

None. The held result remains stored. A preview never performs removal. Keep this exercise at preview only.

لم تحرر شيئًا. تبقى النتيجة المحجوزة محفوظة. المعاينة لا تزيل البيانات، فاكتف بها في هذا التمرين.

</details>

### 26 · Restore a private lab · استعادة مختبر خاص

**Evidence** — Compare both counts and digests and record audit_valid before stopping the restored service.

**الدليل** — قارن العددين والبصمتين وسجّل audit_valid قبل إيقاف الخدمة المستعادة.

Can equal event totals establish that evidence was recovered?

هل يكفي تطابق عددي الأحداث لإثبات استعادة الأدلة؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Check receipt bytes against the earlier digest, confirm the audit chain and verify that the service uses the restored directory.

قارن بايتات الإيصال بالبصمة السابقة وتحقق من سلسلة التدقيق ومن استخدام الخدمة للمجلد المستعاد.

</details>

### 27 · A transfer threshold · عتبة حجم النقل

**Evidence** — List both fields, the threshold pair and one plausible scheduled task.

**الدليل** — اذكر الحقلين والعتبتين ومهمة مجدولة محتملة.

By how much does each value exceed its threshold?

بكم تجاوزت كل قيمة عتبتها؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The volume exceeds the threshold by 500,000 bytes and the port number by 5,848. Neither number identifies content.

تجاوز الحجم العتبة بمقدار ٥٠٠٬٠٠٠ بايت، وتجاوز رقم المنفذ العتبة بمقدار ٥٬٨٤٨. لا تحدد القيمتان المحتوى.

</details>

### 28 · Reported configuration · الإعدادات المبلّغ عنها

**Evidence** — Report both priorities and request an independent update record.

**الدليل** — اذكر الأولويتين واطلب سجل تحديث مستقلاً.

Should an unanswered control be counted as compliant?

هل يُعد عنصر المراجعة غير المجاب عنه مطابقًا للمتطلبات؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

Leave it unknown. The exercise contains two supplied statements and no live configuration measurement.

اتركه مجهولًا. يضم التمرين إفادتين فقط ولا يجري قياسًا مباشرًا لإعدادات الجهاز.

</details>

### 29 · Preview a Sigma selection · معاينة اختيار Sigma

**Evidence** — Explain the two counts and leave the preview unsaved.

**الدليل** — فسّر العددين وأغلق المعاينة دون حفظ القاعدة.

Why do the preview and the SSH file yield different counts?

لماذا يختلف عدد المطابقات في المعاينة عن ملف SSH؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

The preview uses eight generated groups of five failures. The separate SSH file has one such group. Record the input scope for each.

تستخدم المعاينة ثماني مجموعات مولّدة من خمس محاولات فاشلة. يضم ملف SSH مجموعة واحدة. سجّل نطاق المدخلين.

</details>

### 30 · An inactive observable · مؤشر مستورد غير نشط

**Evidence** — Record the STIX source ID, status, confidence and a matching event ID.

**الدليل** — سجّل معرّف مصدر STIX والحالة والثقة ورقم حدث يحمل العنوان.

Why leave the imported address inactive when a matching event exists?

لماذا نترك العنوان المستورد غير نشط رغم وجود حدث مطابق؟

<details>
<summary>Review after answering · راجع بعد الإجابة</summary>

An address match establishes co-occurrence. Verify the source, age and context before any separate activation decision.

تثبت المطابقة ورود العنوان. راجع المصدر وعمر المعلومة والسياق قبل اتخاذ قرار مستقل بشأن التفعيل.

</details>

## Extra practice and reading · تطبيق إضافي ومراجع

After card 24 use the [experimental anomaly lab](AI-ENGINE.md) on an authorized synthetic export. Compare false positives for the two models. Then identify one reason why a small sample might change your priority order. Report the denominator and the missed shifts alongside any aggregate score.

بعد البطاقة ٢٤ جرّب [مختبر الشذوذ التجريبي](AI-ENGINE.md) على ملف تدريب اصطناعي. قارن عدد الإنذارات الكاذبة بين النموذجين واذكر سببًا لتأثير صغر العينة على ترتيب المراجعة. دوّن حجم العينة وعدد التغيرات التي فاتت النموذج مع الدرجة الإجمالية.

The following official references are optional. Opening a link needs internet access. Never send files, credentials or lab answers to external sites. المراجع الآتية اختيارية وتتطلب اتصالًا بالإنترنت. لا تُرسل ملفات أو بيانات دخول أو إجابات إلى مواقع خارجية.

| Practice · التطبيق | Official reading · المرجع |
|---|---|
| 1–2, 13–15 · UTC comparisons · مقارنة الأوقات | [Python datetime](https://docs.python.org/3/library/datetime.html) |
| 3, 27 · Flows and packet numbers · التدفقات وأرقام الحزم | [Wireshark User’s Guide](https://www.wireshark.org/docs/wsug_html_chunked/) |
| 5, 8, 28 · Evidence for a reported control · أدلة الضوابط المبلّغ عنها | [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework) |
| 9–10, 18–21 · Incident decisions and reporting · قرارات الحوادث والتقارير | [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) |
| 22–23 · Signature checks · التحقق من التوقيع | [Ed25519 verification](https://cryptography.io/en/stable/hazmat/primitives/asymmetric/ed25519/) |
| 26 · Database snapshots · نسخ قاعدة البيانات | [SQLite backup reference](https://www.sqlite.org/backup.html) |
| 29 · Rule definitions · تعريف القواعد | [Sigma Rules Specification](https://sigmahq.io/sigma-specification/specification/sigma-rules-specification.html) |
| 30 · Observable exchange · تبادل المؤشرات | [OASIS Introduction to STIX](https://oasis-open.github.io/cti-documentation/stix/intro.html) |
