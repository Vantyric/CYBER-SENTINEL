"""Bilingual exercises. The ten exhibit groups come from the seeded cases.

All additional downloads are generated here. They contain no user records.
"""

import json
from datetime import UTC, datetime, timedelta

# Index in lab.seed's cases and the rules to follow in that case.
EXHIBITS = (
    (0, ("CS-001",)),
    (0, ("CS-002",)),
    (4, ("CS-009",)),
    (1, ("CS-006",)),
    (2, ("CS-010",)),
    (3, ("CS-008",)),
    (0, ("CS-001",)),
    (5, ("CS-005",)),
    (6, ("CS-011", "CS-012")),
    (0, ("CS-001", "CS-002")),
)

BASIC = "Beginner", "مبتدئ"
MID = "Intermediate", "متوسط"
ADV = "Advanced", "متقدم"


def fixture(name, *events):
    """Stable JSON Lines file with its own host, occurrence times and record IDs."""
    start = datetime(2026, 1, 8, 9, tzinfo=UTC)
    host = f"training-{name.split('-')[0]}"
    return name + ".jsonl", "".join(
        json.dumps(
            dict(
                host=host,
                event_type=kind,
                timestamp=(start + timedelta(seconds=seconds)).isoformat(),
                source_ip="198.51.100.201",
                username="trainee",
                source_type="windows",
                event_code={
                    "login_success": "4624",
                    "login_failed": "4625",
                    "account_change": "4738",
                    "security_change": "4719",
                }[kind],
                event_id=f"{name}-{index}",
                tags=["synthetic"],
            )
        )
        + "\n"
        for index, (seconds, kind) in enumerate(events, 1)
    )


def card(
    exhibit,
    level,
    title,
    description,
    goal,
    first,
    second,
    question,
    hint,
    finding,
    limit,
    success,
    *,
    files=(),
    commands=(),
):
    """Build equivalent language views, keeping every action and answer together."""

    def language(i):
        follow_up = ("Which conclusion needs another source?", "أي استنتاج يحتاج إلى مصدر آخر؟")
        return dict(
            title=title[i],
            level=level[i],
            description=description[i],
            objective=goal[i],
            task=goal[i],
            steps=[first[i], second[i]],
            guide=hint[i],
            question=question[i],
            questions=[question[i], follow_up[i]],
            answer=finding[i],
            answers=[finding[i], limit[i]],
            expected_results=finding[i],
            limitations=limit[i],
            success=success[i],
            report=f"{title[i]} · {finding[i]} {limit[i]}",
        )

    return dict(
        exhibit=exhibit,
        files=[dict(name=n, text=s) for n, s in files],
        commands=list(commands),
        ar=language(1),
        **language(0),
    )


LESSONS = (
    card(
        1,
        BASIC,
        ("Sign-in burst", "محاولات دخول متقاربة"),
        (
            "One client records a burst of failures on auth-01.",
            "سجّل عميل واحد محاولات فاشلة متقاربة على auth-01.",
        ),
        ("Test the five-minute threshold.", "اختبر عتبة الدقائق الخمس."),
        (
            "Follow CS-001 from this case. Write down each supporting event ID.",
            "افتح تنبيه CS-001 المرتبط بالحادثة ودوّن أرقام الأحداث الداعمة.",
        ),
        (
            "Compare the client, host, account and first and fifth occurrence times.",
            "قارن العميل والجهاز والحساب ووقتي الحدثين الأول والخامس.",
        ),
        ("Which failures qualify together?", "ما المحاولات التي تُحتسب معاً؟"),
        (
            "Compare occurrence times in raw JSON to the second.",
            "راجع وقت الوقوع بالثواني في JSON الأصلي.",
        ),
        (
            "Five failures share auth-01, lab-user and 198.51.100.13 within four minutes.",
            "وقعت خمس محاولات فاشلة خلال أربع دقائق على auth-01 للحساب lab-user من 198.51.100.13.",
        ),
        (
            "A stale saved password can also cause this pattern.",
            "قد تفسر كلمة مرور قديمة محفوظة هذا النمط أيضاً.",
        ),
        (
            "List five IDs, the shared group and its elapsed time.",
            "اذكر الأرقام الخمسة والمجموعة المشتركة والفارق الزمني.",
        ),
    ),
    card(
        2,
        BASIC,
        ("The next sign-in", "الدخول التالي"),
        ("A success follows unsuccessful attempts.", "تلت محاولات فاشلة عملية دخول ناجحة."),
        ("Explain the evidence chosen by CS-002.", "فسّر اختيار الأدلة في CS-002."),
        (
            "Open the linked alert and sort its events by time.",
            "افتح التنبيه المرتبط ورتّب أحداثه زمنياً.",
        ),
        (
            "Search Events for host:auth-01 username:lab-user with time filters cleared. Inspect the same interval.",
            "امسح مرشحات الوقت وابحث في الأحداث عن host:auth-01 username:lab-user وراجع الفترة نفسها.",
        ),
        (
            "Why are some earlier failures absent from the links?",
            "لماذا غابت بعض المحاولات السابقة عن الروابط؟",
        ),
        (
            "The rule cites the three most recent qualifying failures.",
            "تستشهد القاعدة بأحدث ثلاث محاولات فاشلة مؤهلة.",
        ),
        (
            "Three failures precede the success within ten minutes. The full group contains five failures.",
            "تسبق النجاح ثلاث محاولات فاشلة ضمن عشر دقائق وتتضمن المجموعة الكاملة خمس محاولات فاشلة.",
        ),
        (
            "Only the account owner or another independent source can confirm session ownership.",
            "يحتاج تحديد صاحب الجلسة إلى تأكيد صاحب الحساب أو مصدر مستقل.",
        ),
        (
            "Identify the successful event and the three preceding IDs, then propose a confirmation step.",
            "حدّد حدث النجاح والأرقام الثلاثة السابقة واقترح خطوة للتأكيد.",
        ),
    ),
    card(
        3,
        BASIC,
        ("DNS in context", "استعلامات DNS ضمن سياقها"),
        (
            "The capture and the sensor case come from separate fixtures.",
            "مصدر ملف الالتقاط يختلف عن عينة حادثة المستشعر.",
        ),
        ("Reconstruct a directional DNS flow.", "أعد بناء تدفق DNS في اتجاه واحد."),
        (
            "Open exercise.pcap in Network analysis and filter Packets by DNS.",
            "افتح exercise.pcap في تحليل الشبكة وصفِّ الحزم بكلمة DNS.",
        ),
        (
            "Match source and destination against the flow table and compare with CS-009.",
            "طابق المصدر والوجهة مع جدول التدفقات وقارنهما بتنبيه CS-009.",
        ),
        ("How many DNS packets appear in this sample?", "كم حزمة DNS تظهر في العينة؟"),
        ("Clear the endpoint filter to see both records.", "امسح مرشح الطرف لعرض السجلين."),
        (
            "The capture includes two DNS packets. Their endpoints are visible in the flow table.",
            "يحتوي الالتقاط على حزمتين من نوع DNS ويظهر الطرفان في جدول التدفقات.",
        ),
        (
            "A query alone cannot establish process execution or a causal link to the sensor alert.",
            "لا يكفي الاستعلام لإثبات تشغيل عملية أو علاقة سببية بتنبيه المستشعر.",
        ),
        (
            "Cite both packet numbers, one source and destination pair and one missing fact.",
            "اذكر رقمي الحزمتين وزوجاً من المصدر والوجهة ومعلومة ناقصة.",
        ),
    ),
    card(
        4,
        BASIC,
        ("Indicator review", "مراجعة مؤشر"),
        (
            "An observed address appears on a local watchlist.",
            "ظهر عنوان مرصود في قائمة مراقبة محلية.",
        ),
        ("Check context before escalating a match.", "تحقّق من السياق قبل تصعيد المطابقة."),
        (
            "Find 192.0.2.99 under Threat intelligence and inspect its source, status and confidence.",
            "ابحث عن 192.0.2.99 في استخبارات التهديدات وراجع مصدره وحالته والثقة.",
        ),
        (
            "Open CS-006 and compare the matching address in the event.",
            "افتح CS-006 وقارن العنوان المطابق في الحدث.",
        ),
        ("Which source supports this match?", "ما مصدر المطابقة؟"),
        ("Check expiry as well as status.", "راجع الصلاحية الزمنية إضافة إلى الحالة."),
        (
            "The address matches the active Synthetic watchlist entry with confidence 85.",
            "يطابق العنوان مدخلاً نشطاً في قائمة Synthetic watchlist بثقة 85.",
        ),
        (
            "The confidence score comes from the fixture. It cannot establish harmful activity.",
            "حددت العينة قيمة الثقة وهي لا تثبت سلوكاً ضاراً.",
        ),
        (
            "Record the indicator source, confidence, event ID and a review decision.",
            "دوّن المصدر والثقة ورقم الحدث وقرار المراجعة.",
        ),
    ),
    card(
        5,
        BASIC,
        ("Policy drift", "تغيّر السياسة"),
        ("A setting change needs an owner review.", "يتطلب تغيير أحد الإعدادات مراجعة المسؤول."),
        ("Separate recorded change from approval.", "ميّز سجل التغيير عن الموافقة عليه."),
        ("Follow CS-010 and note the host and event time.", "تتبّع CS-010 ودوّن الجهاز ووقت الحدث."),
        (
            "Find the host under Assets and identify the owner.",
            "ابحث عن الجهاز في الأصول وحدّد المسؤول.",
        ),
        ("Who should check the change schedule?", "من يراجع جدول التغيير؟"),
        (
            "The assignee on an alert can differ from the asset owner.",
            "قد يختلف مسؤول التنبيه عن مسؤول الأصل.",
        ),
        (
            "The event records a policy change on an asset assigned to Lab team.",
            "سجّل الحدث تغييراً في سياسة أصل مسند إلى Lab team.",
        ),
        (
            "Approval must be checked against an independent change ticket.",
            "تتطلب الموافقة مراجعة طلب تغيير مستقل.",
        ),
        (
            "Write a handoff with the host, time, owner and the missing approval.",
            "اكتب ملخصاً يذكر الجهاز والوقت والمسؤول والموافقة الناقصة.",
        ),
    ),
    card(
        6,
        MID,
        ("Harmless marker", "علامة تدريب آمنة"),
        (
            "Two separate fixtures illustrate a string and a digest.",
            "توضح عينتان مستقلتان الفرق بين النص والبصمة.",
        ),
        ("Interpret the scope of a YARA match.", "فسّر نطاق مطابقة YARA."),
        (
            "Open marker.txt in File analysis. Record the matched rule and SHA-256.",
            "افتح marker.txt في تحليل الملفات وسجّل القاعدة وبصمة SHA-256.",
        ),
        (
            "Compare with the file_hash in the event linked to CS-008.",
            "قارنها بقيمة file_hash في الحدث المرتبط بتنبيه CS-008.",
        ),
        ("Should these file digests agree?", "هل يُفترض أن تتطابق البصمتان؟"),
        (
            "One fixture uses SENTINEL_TEST and the other CYBER SENTINEL TEST.",
            "تستخدم إحدى العينتين SENTINEL_TEST والأخرى CYBER SENTINEL TEST.",
        ),
        (
            "LabMarker matches the literal in marker.txt. The recorded hash in CS-008 is different.",
            "تطابق LabMarker النص في marker.txt وتختلف البصمة المسجلة في CS-008.",
        ),
        (
            "A literal match does not identify every byte or determine whether a file is harmful.",
            "لا تعرّف مطابقة النص جميع البايتات ولا تحدد ما إذا كان الملف ضاراً.",
        ),
        (
            "Cite both digests and explain why the harmless samples differ.",
            "اذكر البصمتين وسبب اختلاف العينتين الآمنتين.",
        ),
    ),
    card(
        7,
        BASIC,
        ("Verify a copy", "التحقق من نسخة"),
        (
            "The sign-in case contains a short intake receipt.",
            "تحتوي حادثة الدخول على إيصال استلام قصير.",
        ),
        ("Check integrity against a separate reference.", "افحص السلامة بالرجوع إلى مرجع مستقل."),
        (
            "Find receipt.txt in Digital forensics. Compare its SHA-256 to the command output.",
            "افتح receipt.txt في الأدلة الرقمية وقارن بصمة SHA-256 بناتج الأمر.",
        ),
        (
            "Run Verify and compare the custody entries before and after.",
            "نفّذ التحقق وقارن سجل الحيازة قبل العملية وبعدها.",
        ),
        ("What changed after verification?", "ما الذي تغيّر بعد التحقق؟"),
        (
            "Reproduce the exact bytes without a trailing newline.",
            "أعد إنشاء البايتات دون سطر جديد في النهاية.",
        ),
        (
            "The digest agrees with the fixture. The chain gains one verification entry.",
            "تطابق البصمة العينة ويُضاف قيد تحقق واحد إلى السجل.",
        ),
        (
            "A current match cannot reconstruct who controlled the original file.",
            "لا تحدد المطابقة الحالية من تحكم بالملف الأصلي.",
        ),
        ("Record the digest, the new action and its time.", "سجّل البصمة والإجراء الجديد ووقته."),
        commands=("printf %s 'Authorized synthetic case receipt' | shasum -a 256",),
    ),
    card(
        8,
        BASIC,
        ("Missing telemetry", "تأخر السجلات"),
        ("A monitored archive has old data.", "سجلات خادم الأرشفة الخاضع للمراقبة قديمة."),
        ("Recognize a visibility gap.", "حدّد فجوة الرصد."),
        (
            "Inspect CS-005 and search Events for host:archive-01 with time filters cleared.",
            "افحص CS-005 وابحث في الأحداث عن host:archive-01 بعد مسح مرشحات الوقت.",
        ),
        (
            "In Assets, compare its expected flag and last event to the time of the lab run.",
            "قارن في الأصول علامة توقع السجلات وآخر حدث بوقت تشغيل المختبر.",
        ),
        ("Is the host necessarily offline?", "هل الجهاز متوقف بالضرورة؟"),
        (
            "Compare the latest heartbeat to the one-hour threshold.",
            "قارن آخر إشارة دورية بعتبة الساعة.",
        ),
        (
            "The latest heartbeat predates lab creation by two hours. The host is marked as expected.",
            "تسبق آخر إشارة إنشاء المختبر بساعتين والجهاز متوقع الإرسال.",
        ),
        (
            "Collection delays and maintenance also explain silence. There is no live connectivity test.",
            "قد يفسر التأخير أو الصيانة غياب السجلات. لا يوجد فحص اتصال حي.",
        ),
        (
            "Cite the heartbeat, the threshold and an alternative explanation.",
            "اذكر الإشارة والعتبة وتفسيراً بديلاً.",
        ),
    ),
    card(
        9,
        MID,
        ("One case, two signals", "حادثة واحدة وإشارتان"),
        (
            "A shared client and an account change appear in one investigation.",
            "يجمع التحقيق بين عميل مشترك وتعديل حساب.",
        ),
        (
            "Distinguish the grouping keys of CS-011 and CS-012.",
            "ميّز مفاتيح التجميع في CS-011 وCS-012.",
        ),
        (
            "Open the linked alerts and compare accounts on workstation-07.",
            "افتح التنبيهين وقارن الحسابات على workstation-07.",
        ),
        (
            "Place the three failures, success and change on one timeline.",
            "رتّب حالات الفشل الثلاث والنجاح والتغيير في تسلسل واحد.",
        ),
        ("Which identity appears in both groups?", "أي هوية تظهر في المجموعتين؟"),
        (
            "CS-011 groups by client and host. CS-012 uses account and host.",
            "تجمع CS-011 حسب العميل والجهاز وتستخدم CS-012 الحساب والجهاز.",
        ),
        (
            "iris, nora and kai share a client. A successful sign-in for iris precedes the change by seven minutes.",
            "تشارك iris وnora وkai عميلاً واحداً. سبق الدخول الناجح للحساب iris التغيير بسبع دقائق.",
        ),
        (
            "The account can be the target of a change. Administrative records must establish the actor.",
            "قد يكون الحساب هدفاً للتغيير. يحتاج تحديد المنفذ إلى سجلات الإدارة.",
        ),
        (
            "Identify both grouping keys, iris and the time difference.",
            "حدّد مفتاحي التجميع والحساب iris وفارق الوقت.",
        ),
    ),
    card(
        10,
        MID,
        ("Brief the reviewer", "إحاطة المراجع"),
        (
            "Two alerts share observations in the sign-in case.",
            "يشترك تنبيهان في أحداث ضمن حادثة الدخول.",
        ),
        ("Count distinct evidence in a targeted report.", "احسب الأحداث الفريدة في تقرير محدد."),
        (
            "Follow both alert links and make a union of their event IDs.",
            "تتبّع رابطَي التنبيه واجمع أرقام الأحداث دون تكرار.",
        ),
        (
            "Open the case, choose Report, confirm and inspect the new report and receipt.txt reference.",
            "افتح الحادثة واختر تقرير ثم أكّد وراجع التقرير الجديد ومرجع receipt.txt.",
        ),
        (
            "Why is the number of distinct observations smaller than the sum?",
            "لماذا يقل عدد الأحداث الفريدة عن المجموع؟",
        ),
        (
            "CS-002 reuses the last three failures in CS-001.",
            "تعيد CS-002 استخدام آخر ثلاث محاولات فاشلة من CS-001.",
        ),
        (
            "The original case contains six unique events across nine alert links.",
            "تضم الحادثة الأصلية ستة أحداث فريدة عبر تسعة روابط للتنبيهات.",
        ),
        (
            "The report records a snapshot. Session ownership remains unconfirmed.",
            "التقرير لقطة زمنية ويظل صاحب الجلسة غير مؤكد.",
        ),
        (
            "Write a handoff with the distinct count, receipt digest and next check.",
            "اكتب إحاطة تتضمن العدد الفريد وبصمة الإيصال والخطوة التالية.",
        ),
    ),
    card(
        9,
        MID,
        ("An account in EVTX", "تعديل حساب في EVTX"),
        (
            "A generated Windows container includes Arabic text, IPv6 and an unmapped code.",
            "يتضمن ملف ويندوز مولّداً نصاً عربياً وIPv6 ورمزاً بلا تصنيف خاص.",
        ),
        (
            "Validate field mapping and account-change chronology.",
            "تحقّق من تحويل الحقول وتسلسل تعديلات الحساب.",
        ),
        (
            "Run the command in the project root and import account.evtx using EVTX.",
            "نفّذ الأمر من جذر المشروع واستورد account.evtx بصيغة EVTX.",
        ),
        (
            "Find host:lab-win-02 without a time filter. Compare event_id, local ID, username and alerts.",
            "ابحث عن host:lab-win-02 دون قيد زمني وقارن event_id والرقم المحلي والحساب والتنبيهات.",
        ),
        (
            "How many changes share the same earlier successful sign-in?",
            "كم تعديلاً يرتبط بتسجيل الدخول الناجح نفسه؟",
        ),
        (
            "Separate account codes 4720, 4724 and 4738 from policy code 4719.",
            "افصل رموز الحساب 4720 و4724 و4738 عن رمز السياسة 4719.",
        ),
        (
            "Six events include three changes linked to one sign-in for متدرّب from 2001:db8::11. Code 9999 remains generic.",
            "تضم الأحداث الستة ثلاثة تعديلات ترتبط بدخول واحد للحساب متدرّب من 2001:db8::11. يبقى الرمز 9999 عاماً.",
        ),
        (
            "The sequence cannot prove who authorized the changes.",
            "لا يثبت التسلسل من وافق على التعديلات.",
        ),
        (
            "List three CS-012 pairs and distinguish local IDs from the source record IDs.",
            "اذكر أزواج CS-012 الثلاثة وميّز الأرقام المحلية عن أرقام المصدر.",
        ),
        commands=(
            "uv run --frozen python -m scripts.synthetic_evtx ../account.evtx --profile account",
        ),
    ),
    card(
        9,
        MID,
        ("Partial EVTX intake", "استيراد EVTX جزئي"),
        (
            "A valid container mixes usable and invalid fields.",
            "ملف صحيح البنية يجمع حقولاً صالحة وأخرى غير صالحة.",
        ),
        (
            "Reconcile accepted and rejected rows across retries.",
            "طابق أعداد السجلات المقبولة والمرفوضة عند إعادة المحاولة.",
        ),
        (
            "Generate partial.evtx and import it in EVTX mode. Inspect Settings → Import history.",
            "ولّد partial.evtx واستورده في وضع EVTX وراجع سجل الاستيراد في الإعدادات.",
        ),
        (
            "Compare Arabic errors with raw JSON, then retry using identical bytes.",
            "قارن الأخطاء العربية مع JSON الأصلي ثم أعد المحاولة بالبايتات نفسها.",
        ),
        ("Which record numbers remain unusable?", "ما أرقام السجلات التي تظل غير صالحة؟"),
        (
            "Look for an invalid address and an out-of-range port in the generator.",
            "راجع العنوان غير الصالح والمنفذ خارج النطاق في المولّد.",
        ),
        (
            "Records 1 and 4 are accepted and then counted as duplicates. Records 2 and 3 are rejected both times.",
            "يُقبل السجلان 1 و4 ثم يُعدّان مكررين، ويُرفض السجلان 2 و3 في المحاولتين.",
        ),
        (
            "Translating diagnostics cannot recover the missing values.",
            "ترجمة الرسائل لا تستعيد القيم المفقودة.",
        ),
        (
            "Report accepted, rejected and duplicate counts for each attempt and keep both IDs.",
            "سجّل المقبول والمرفوض والمكرر لكل محاولة واحتفظ برقمي المحاولتين.",
        ),
        commands=(
            "uv run --frozen python -m scripts.synthetic_evtx ../partial.evtx --profile partial",
        ),
    ),
    card(
        1,
        MID,
        ("A window across two batches", "نافذة زمنية عبر دفعتين"),
        ("A five-minute sequence is split across files.", "ينقسم تسلسل مدته خمس دقائق بين ملفين."),
        (
            "Verify correlation at the inclusive time boundary.",
            "اختبر الربط عند الحد الزمني المشمول.",
        ),
        (
            "Download both files. Import split-a.jsonl as JSONL, then search Alerts for host:training-split.",
            "نزّل الملفين واستورد split-a.jsonl بصيغة JSONL ثم ابحث عن host:training-split في التنبيهات.",
        ),
        (
            "Import split-b.jsonl and inspect the CS-001 events and import IDs.",
            "استورد split-b.jsonl وافحص أحداث CS-001 وأرقام الاستيراد.",
        ),
        (
            "Can a record exactly 300 seconds later complete the group?",
            "هل يُكمل سجل لاحق بفارق 300 ثانية تماماً المجموعة؟",
        ),
        (
            "Check occurrence times without a recent-hours filter.",
            "راجع أوقات الوقوع دون مرشح الساعات الأخيرة.",
        ),
        (
            "Three failures in the first file produce no CS-001 on that host. The second adds two and completes the window.",
            "لا تحقق المحاولات الثلاث الأولى شرط CS-001 لهذا الجهاز. تضيف الدفعة الثانية محاولتين وتكتمل النافذة.",
        ),
        (
            "This small example exercises available context. Large replays can omit older rows.",
            "يختبر المثال سياقاً متاحاً وقد تُقتطع سجلات أقدم عند زيادة الحجم.",
        ),
        (
            "Show five links, two batch IDs and a 300-second interval.",
            "اعرض خمسة روابط ورقمي دفعتين وفارق 300 ثانية.",
        ),
        files=(
            fixture("split-a", (0, "login_failed"), (60, "login_failed"), (120, "login_failed")),
            fixture("split-b", (180, "login_failed"), (300, "login_failed")),
        ),
    ),
    card(
        9,
        ADV,
        ("A nearer sign-in arrives late", "وصول متأخر لدخول أقرب زمنياً"),
        (
            "A closer supporting event arrives after analyst review.",
            "يصل حدث داعم أقرب زمنياً بعد مراجعة المحلل.",
        ),
        (
            "Distinguish accumulated support from the latest match.",
            "ميّز الأدلة المتراكمة عن آخر مطابقة.",
        ),
        (
            "Import late-a.jsonl as JSONL. Find CS-012 on training-late and add a note via Update.",
            "استورد late-a.jsonl بصيغة JSONL. ابحث عن CS-012 على training-late وأضف ملاحظة عبر تحديث.",
        ),
        (
            "Record the alert ID, import late-b.jsonl, then inspect the same alert and history.",
            "سجّل رقم التنبيه واستورد late-b.jsonl ثم راجع التنبيه نفسه وسجله.",
        ),
        ("Which sign-in does the latest match use?", "أي دخول تستخدمه المطابقة الأخيرة؟"),
        (
            "Compare the event one second before the change with the one fifteen minutes earlier.",
            "قارن الحدث السابق للتغيير بثانية مع الحدث السابق له بخمس عشرة دقيقة.",
        ),
        (
            "The same alert retains the note and three cumulative events. The nearer sign-in and change form the latest pair.",
            "يحتفظ التنبيه نفسه بالملاحظة وثلاثة أحداث متراكمة. يتألف الزوج الأخير من الدخول الأقرب والتغيير.",
        ),
        (
            "Changing arrival order can change accumulated history. Neither pair identifies the operator.",
            "قد يتغير السجل المتراكم بتغير ترتيب الوصول ولا يحدد أي من الزوجين المنفذ.",
        ),
        (
            "Cite the unchanged alert ID, note, three linked IDs and latest pair.",
            "اذكر رقم التنبيه الثابت والملاحظة والأرقام الثلاثة والزوج الأخير.",
        ),
        files=(
            fixture("late-a", (0, "login_success"), (900, "account_change")),
            fixture("late-b", (899, "login_success")),
        ),
    ),
    card(
        9,
        MID,
        ("Equal timestamps", "تساوي الأوقات"),
        (
            "A sign-in and a change share an occurrence time.",
            "يتزامن دخول وتغيير في وقت الوقوع نفسه.",
        ),
        ("Test the strict precedence required by CS-012.", "اختبر شرط الأسبقية الزمنية في CS-012."),
        (
            "Import tie.jsonl as JSONL and compare the timestamps of both training-tie events.",
            "استورد tie.jsonl بصيغة JSONL وقارن وقتَي الحدثين على training-tie.",
        ),
        (
            "Filter Alerts on that host and compare rule IDs with the linked Windows example.",
            "رشّح التنبيهات حسب ذلك الجهاز وقارن أرقام القواعد بمثال ويندوز المرتبط.",
        ),
        ("Can local row order establish precedence?", "هل يثبت ترتيب الأرقام المحلية الأسبقية؟"),
        (
            "Check full timestamps in JSON before comparing IDs.",
            "راجع الوقت كاملاً في JSON قبل مقارنة الأرقام.",
        ),
        (
            "The change produces CS-004. CS-012 requires an earlier success and cannot use the tied event.",
            "ينتج عن التغيير CS-004 وتتطلب CS-012 نجاحاً أسبق فلا تستخدم الحدث المتزامن.",
        ),
        (
            "The source clock may lack enough precision to order the actions.",
            "قد لا تكفي دقة ساعة المصدر لترتيب الإجراءين.",
        ),
        (
            "Show both IDs, equal timestamps and the rule that did match.",
            "اعرض الرقمين والوقتين المتساويين والقاعدة التي طابقت.",
        ),
        files=(fixture("tie", (1, "login_success"), (1, "account_change")),),
    ),
    card(
        2,
        BASIC,
        ("The same file twice", "استيراد الملف مرتين"),
        ("A completed export is submitted again.", "أُعيد تقديم ملف سبق استيراده بنجاح."),
        (
            "Separate an import attempt from new observations.",
            "ميّز محاولة الاستيراد عن الأحداث الجديدة.",
        ),
        (
            "Import sample-data/log-ssh.txt as SSH. Save the accepted count and find host:lab-gateway.",
            "استورد sample-data/log-ssh.txt بصيغة SSH وسجّل المقبول وابحث عن host:lab-gateway.",
        ),
        (
            "Submit the same file as a new import and compare the two history rows.",
            "أرسل الملف نفسه كاستيراد جديد وقارن محاولتي السجل.",
        ),
        ("Did the stored observations double?", "هل تضاعف عدد الأحداث المخزنة؟"),
        (
            "Use a fresh lab with no prior lab-gateway import.",
            "ابدأ بمختبر جديد لم يسبق استيراد lab-gateway إليه.",
        ),
        (
            "The second attempt records six duplicates and zero new events. Six original events remain.",
            "تسجّل المحاولة الثانية ستة مكررات وصفر أحداث جديدة وتبقى الأحداث الستة الأصلية.",
        ),
        (
            "A duplicate count alone says nothing about the completeness of the source export.",
            "لا يكفي عدد المكررات لتقييم اكتمال تصدير المصدر.",
        ),
        (
            "Record two attempt IDs, the same file digest and the unchanged event count.",
            "دوّن رقمي المحاولتين وبصمة الملف المشتركة وعدد الأحداث الثابت.",
        ),
    ),
    card(
        5,
        MID,
        ("Recover a format error", "معالجة خطأ في الصيغة"),
        (
            "A JSON Lines record is submitted as a Windows binary log.",
            "قُدّم سجل JSON Lines كملف ويندوز ثنائي.",
        ),
        (
            "Use the original bytes to retry with corrected settings.",
            "استخدم البايتات الأصلية لإعادة المحاولة بإعدادات مصححة.",
        ),
        (
            "Import retry.jsonl with EVTX selected. Find the failed attempt in Settings → Import history.",
            "استورد retry.jsonl مع اختيار EVTX واعثر على المحاولة الفاشلة في سجل الاستيراد بالإعدادات.",
        ),
        (
            "Choose Retry import, use the identical file and choose JSONL. Check the new attempt.",
            "اختر إعادة الاستيراد والملف نفسه وصيغة JSONL ثم افحص المحاولة الجديدة.",
        ),
        ("How can you tie the success to the earlier failure?", "كيف تربط النجاح بالفشل السابق؟"),
        ("Compare retry_of and SHA-256 in JSON.", "قارن retry_of وSHA-256 في JSON."),
        (
            "The first attempt fails without events. The retry accepts one policy change and references the failed attempt.",
            "تفشل الأولى دون أحداث وتقبل الإعادة تغيير سياسة واحداً وتشير إلى المحاولة الفاشلة.",
        ),
        (
            "A successful parse alone cannot establish the accuracy of a policy record.",
            "نجاح القراءة وحده لا يثبت صحة سجل السياسة.",
        ),
        (
            "Show the failed ID, retry reference and one stored training-retry event.",
            "اعرض رقم الفشل ومرجع الإعادة وحدث training-retry المخزن.",
        ),
        files=(fixture("retry", (0, "security_change")),),
    ),
    card(
        4,
        MID,
        ("Promote a reviewed subset", "إنشاء حادثة من نتائج مراجعة"),
        (
            "A saved search returns more observations than one review needs.",
            "يعرض البحث المحفوظ أحداثاً أكثر مما تحتاجه المراجعة.",
        ),
        (
            "Preserve a search hypothesis while narrowing case scope.",
            "احتفظ بفرضية البحث عند تحديد نطاق الحادثة.",
        ),
        (
            "In Events search source_ip:192.0.2.99 and save a hunt named Lab subset without a time limit.",
            "ابحث في الأحداث عن source_ip:192.0.2.99 واحفظ بحثاً باسم Lab subset دون حد زمني.",
        ),
        (
            "Run that hunt, review one event, then use Promote to case with only that ID.",
            "شغّل البحث وراجع حدثاً واحداً ثم أنشئ حادثة من نتيجة البحث مستخدماً رقمه وحده.",
        ),
        ("Which events enter the new case?", "أي أحداث تدخل في الحادثة الجديدة؟"),
        (
            "Compare the saved criteria and case event IDs.",
            "قارن معايير البحث المحفوظ وأرقام أحداث الحادثة.",
        ),
        (
            "The case preserves the hunt reference and the one reviewed event.",
            "تحتفظ الحادثة بمرجع البحث والحدث الوحيد الذي راجعته.",
        ),
        (
            "Other matches still require review. The case does not include all search results.",
            "تحتاج المطابقات الأخرى إلى مراجعة ولا تشمل الحادثة جميع النتائج.",
        ),
        (
            "Record the query, hunt ID, case ID and the single event ID.",
            "دوّن الاستعلام ورقم البحث والحادثة والحدث الوحيد.",
        ),
    ),
    card(
        3,
        MID,
        ("Analyst priority decision", "قرار أولوية المحلل"),
        (
            "A sensor's original priority and the review decision can differ.",
            "قد تختلف أولوية المستشعر الأصلية عن قرار المراجع.",
        ),
        (
            "Document a severity change without altering the original event.",
            "وثّق تغيير خطورة التنبيه مع إبقاء الحدث الأصلي.",
        ),
        (
            "Open the linked CS-009 and inspect the event severity.",
            "افتح CS-009 المرتبط وافحص خطورة الحدث.",
        ),
        (
            "In Update choose medium, enter a reason describing this synthetic fixture and add a review note.",
            "اختر خطورة متوسطة في تحديث واكتب سبباً يوضح أن العينة تدريبية وأضف ملاحظة مراجعة.",
        ),
        ("Where is the previous observation still visible?", "أين تظهر المشاهدة السابقة؟"),
        (
            "Inspect the event again and compare the alert history.",
            "افحص الحدث مجدداً وقارن سجل التنبيه.",
        ),
        (
            "The alert shows medium and records the explanation. The high-priority source event remains unchanged.",
            "يعرض التنبيه خطورة متوسطة ويسجّل التفسير ويبقى الحدث الأصلي عالي الخطورة.",
        ),
        (
            "A priority decision does not validate the sensor's conclusion.",
            "قرار الأولوية لا يؤكد استنتاج المستشعر.",
        ),
        (
            "Quote the two severity fields and identify the review reason and actor.",
            "اذكر درجتي الخطورة وسبب المراجعة ومن أجراها.",
        ),
    ),
    card(
        5,
        MID,
        ("Reports at two times", "تقريران في وقتين مختلفين"),
        ("A new receipt arrives after a case report.", "وصل إيصال جديد بعد إنشاء تقرير حادثة."),
        ("Verify that a saved snapshot stays fixed.", "تحقّق من ثبات لقطة التقرير المحفوظ."),
        (
            "Create a report from the linked policy case and note its evidence IDs. Add the attached policy-note.txt as evidence.",
            "أنشئ تقريراً من حادثة السياسة المرتبطة وسجّل أرقام الأدلة. أضف policy-note.txt المرفق كدليل.",
        ),
        (
            "Reopen the first report, then create another report for the same case and compare.",
            "افتح التقرير الأول مجدداً ثم أنشئ تقريراً آخر للحادثة نفسها وقارن.",
        ),
        ("Which snapshot includes the new receipt?", "أي لقطة تتضمن الإيصال الجديد؟"),
        (
            "Check for a newer-evidence notice and compare the actual references.",
            "راجع إشعار وجود أدلة أحدث وقارن المراجع الفعلية.",
        ),
        (
            "Only the later report cites the new evidence ID. The first keeps its previous references.",
            "لا يذكر رقم الدليل الجديد إلا التقرير الأحدث ويحتفظ الأول بمراجعه السابقة.",
        ),
        (
            "The receipt records a review request. Independent approval is still missing.",
            "يوثّق الإيصال طلب المراجعة وتظل الموافقة المستقلة ناقصة.",
        ),
        (
            "Provide both report IDs, the new reference and the difference in evidence counts.",
            "اذكر رقمي التقريرين والمرجع الجديد وفارق عدد الأدلة.",
        ),
        files=(("policy-note.txt", "Synthetic policy review requested."),),
    ),
    card(
        5,
        ADV,
        ("A reader loses access", "سحب وصول قارئ"),
        (
            "A colleague reviews a single case using a separate training account.",
            "يراجع زميل حادثة واحدة بحساب تدريب مستقل.",
        ),
        (
            "Check that case permissions follow saved reports.",
            "تحقّق من تطبيق صلاحيات الحادثة على التقارير المحفوظة.",
        ),
        (
            "As administrator, create a temporary SOC Analyst in Settings → Accounts. Grant reader access on the policy case and create a report from that case.",
            "بصفتك مديراً أنشئ محلل عمليات أمنية مؤقتاً في حسابات الإعدادات. امنحه قراءة حادثة السياسة وأنشئ تقريراً من الحادثة.",
        ),
        (
            "In a separate browser sign in as that analyst and open the report. Remove the reader as administrator, then reload the analyst's case and report lists.",
            "سجّل الدخول بالحساب الآخر في متصفح مستقل وافتح التقرير. احذف القارئ من صلاحيات الحادثة كمدير ثم أعد تحميل قائمتي الحوادث والتقارير لدى المحلل.",
        ),
        ("Which items disappear after revocation?", "ما العناصر التي تختفي بعد سحب الصلاحية؟"),
        (
            "Use a new targeted report and record its ID. Assignment text does not grant membership.",
            "استخدم تقريراً محدداً جديداً وسجّل رقمه. تسمية المسؤول لا تمنح العضوية.",
        ),
        (
            "The reader can initially read the case without editing it. Neither the case nor its report appears on fresh requests after removal.",
            "يستطيع القارئ عرض الحادثة دون تعديلها ثم تختفي هي وتقريرها عند إعادة الطلب بعد إزالة العضوية.",
        ),
        (
            "Revocation cannot recall an already downloaded copy. Workspace events remain shared.",
            "لا يسحب إلغاء الصلاحية نسخة سبق تنزيلها وتبقى أحداث مساحة العمل مشتركة.",
        ),
        (
            "Record before and after visibility for both IDs and disable the temporary account.",
            "سجّل حالة ظهور الرقمين قبل السحب وبعده وعطّل الحساب المؤقت.",
        ),
    ),
    card(
        7,
        MID,
        ("Custody handoff", "تسليم الحيازة"),
        ("An evidence custodian changes during review.", "يتغير حائز الدليل أثناء المراجعة."),
        ("Separate custody history from case membership.", "ميّز سجل الحيازة عن عضوية الحادثة."),
        (
            "Open exercise-07.json and export the custody manifest. Save the owner and chain_head.",
            "افتح exercise-07.json وصدّر سجل الحيازة واحفظ المسؤول وchain_head.",
        ),
        (
            "Transfer custody to Lab reviewer, export a second manifest and compare the two.",
            "انقل الحيازة إلى Lab reviewer وصدّر سجلاً ثانياً وقارنهما.",
        ),
        ("What stays constant through the handoff?", "ما الذي يبقى ثابتاً عند التسليم؟"),
        (
            "Compare SHA-256 first, then the newest entry's previous and owner fields.",
            "قارن SHA-256 ثم حقلي السابق والمسؤول في القيد الأحدث.",
        ),
        (
            "The file digest stays constant while the head and custody owner change.",
            "تبقى بصمة الملف ثابتة ويتغيّر رأس السلسلة وحائز الدليل.",
        ),
        (
            "A custody label grants no account permissions and cannot prove a physical transfer.",
            "لا تمنح تسمية الحائز صلاحيات حساب ولا تثبت تسليماً مادياً.",
        ),
        (
            "Record both chain heads, the same digest and the actor who entered the transfer.",
            "سجّل رأسي السلسلة والبصمة المشتركة ومن سجّل التسليم.",
        ),
    ),
    card(
        7,
        ADV,
        ("Independent signature check", "تحقق مستقل من توقيع"),
        (
            "A reviewer receives bytes and a signed custody receipt.",
            "يتلقى المراجع البايتات وإيصال حيازة موقّعاً.",
        ),
        (
            "Distinguish an unknown signing key from a trusted one.",
            "ميّز مفتاح توقيع مجهولاً عن مفتاح موثوق.",
        ),
        (
            "On an isolated signing machine with the project installed, use a new private directory outside Git. Save the attached lab-original.txt there. In the lab, add that file to this case and export its manifest as receipt.json in the same private directory.",
            "استخدم جهاز توقيع معزولاً عليه المشروع ومجلداً خاصاً جديداً خارج Git. احفظ فيه lab-original.txt المرفق. أضف الملف للحادثة في المختبر وصدّر سجل حيازته باسم receipt.json في المجلد الخاص نفسه.",
        ),
        (
            "From the project root set D to the absolute private directory path. Run these commands individually with a temporary passphrase and verify the public key fingerprint separately.",
            "من جذر المشروع اضبط D على المسار المطلق للمجلد الخاص. شغّل الأوامر منفردة بعبارة مرور مؤقتة وتحقق من بصمة المفتاح العام بشكل منفصل.",
        ),
        ("Why does the result change with the trust option?", "لماذا تتغير النتيجة مع خيار الثقة؟"),
        (
            "Keep the private key off the service. The first check intentionally returns a nonzero status.",
            "أبقِ المفتاح الخاص بعيداً عن الخدمة. يُرجع الفحص الأول رمز خروج غير صفري عن قصد.",
        ),
        (
            "The first result is untrusted. With the independently accepted public key the same packet verifies as valid.",
            "النتيجة الأولى غير موثوق. ومع المفتاح العام المعتمد مستقلاً تصبح الحزمة نفسها صحيحة.",
        ),
        (
            "This local signature cannot establish a trusted timestamp or prove that the receipt is the latest one.",
            "لا يثبت التوقيع المحلي وقتاً موثوقاً ولا أن الإيصال هو الأحدث.",
        ),
        (
            "Record the key fingerprint and both statuses. Keep all training keys outside Git.",
            "سجّل بصمة المفتاح والحالتين وأبقِ مفاتيح التدريب خارج Git.",
        ),
        files=(("lab-original.txt", "Local synthetic signing exercise.\n"),),
        commands=(
            'uv run --frozen python -m scripts.sign_evidence init "${D:?}/lab-key.pem" "$D/lab-public.pem"',
            'uv run --frozen python -m scripts.sign_evidence sign "${D:?}/receipt.json" "$D/lab-original.txt" "$D/lab-key.pem" "$D/signed.json"',
            'uv run --frozen python -m scripts.check_signature "${D:?}/signed.json" "$D/lab-original.txt"',
            'uv run --frozen python -m scripts.check_signature "${D:?}/signed.json" "$D/lab-original.txt" --trust "$D/lab-public.pem"',
        ),
    ),
    card(
        8,
        ADV,
        ("Replay coverage", "حدود تغطية إعادة الفحص"),
        (
            "Manual replay selects recent insertions and supplements expected sources.",
            "تختار إعادة الفحص أحدث الإدخالات وتستكملها بسجلات المصادر المتوقعة.",
        ),
        (
            "Read the selection limit and recognize missing context.",
            "اقرأ حد الاختيار وتعرّف على السياق الناقص.",
        ),
        (
            "Record the Events total and the linked archive alert ID in a fresh lab.",
            "سجّل مجموع الأحداث ورقم تنبيه الأرشيف المرتبط في مختبر جديد.",
        ),
        (
            "Run Detection rules → Run rules twice. Compare the selection size, warnings and archive alert links.",
            "شغّل القواعد من صفحة قواعد الكشف مرتين. قارن حجم الاختيار والتحذيرات وروابط تنبيه الأرشيف.",
        ),
        (
            "Does a second evaluation duplicate the archive finding?",
            "هل يكرّر التقييم الثاني تنبيه الأرشيف؟",
        ),
        (
            "Use the recent-insertion count and distinguish the 25,000 manual limit from the 5,000 import context.",
            "راجع عدد الإدخالات الحديثة وميّز حد 25,000 اليدوي عن حد 5,000 لسياق الاستيراد.",
        ),
        (
            "The fresh lab fits in the manual window without truncation. The unchanged archive trigger retains one alert ID.",
            "يتّسع النطاق اليدوي للمختبر الجديد دون اقتطاع ويحتفظ سبب تنبيه الأرشيف الثابت برقم تنبيه واحد.",
        ),
        (
            "A later replay on a larger workspace can exclude relevant history. A zero count of new alerts cannot establish coverage.",
            "قد تستبعد إعادة الفحص في مساحة أكبر سجلات مهمة ولا يثبت غياب التنبيهات الجديدة شمول التغطية.",
        ),
        (
            "Give the selection count, limit, truncation state and unchanged alert ID.",
            "اذكر حجم الاختيار وحدّه وحالة الاقتطاع ورقم التنبيه الثابت.",
        ),
    ),
    card(
        6,
        MID,
        ("Place a retention hold", "وضع حجز احتفاظ"),
        (
            "A training file analysis must be preserved for review.",
            "يجب الاحتفاظ بنتيجة تحليل ملف تدريبي للمراجعة.",
        ),
        (
            "Inspect retention eligibility without removing data.",
            "افحص أهلية الاحتفاظ دون إزالة بيانات.",
        ),
        (
            "As administrator, open Retention in Settings and preview file analyses. Locate marker.txt and note its size and eligibility.",
            "كمدير افتح الاحتفاظ في الإعدادات وعاين تحليلات الملفات. ابحث عن marker.txt وسجّل حجمه وأهليته.",
        ),
        (
            "Place a hold on that result and refresh the preview. Leave the hold in place. Do not execute removal.",
            "ضع حجزاً على النتيجة وأعد المعاينة. اترك الحجز قائماً وامتنع عن تنفيذ الإزالة.",
        ),
        ("What prevents this result from being removed?", "ما الذي يحمي هذه النتيجة من الإزالة؟"),
        (
            "A recent file can already be protected by age.",
            "قد يكون الملف الحديث محمياً أصلاً بحد العمر.",
        ),
        (
            "The held file remains present and ineligible for removal even after reaching the age limit.",
            "تبقى نتيجة الملف المحجوز موجودة وغير مؤهلة للإزالة حتى بعد بلوغ حد العمر.",
        ),
        (
            "A hold does not create a backup. The preview alone frees no storage.",
            "لا يُنشئ الحجز نسخة احتياطية ولا توفر المعاينة وحدها أي مساحة.",
        ),
        (
            "Show the result ID, file size and held status in a second preview.",
            "اعرض رقم النتيجة وحجم الملف وحالة الحجز في معاينة ثانية.",
        ),
    ),
    card(
        10,
        ADV,
        ("Restore a private lab", "استعادة مختبر خاص"),
        (
            "An offline SQLite exercise tests a separate restoration directory.",
            "يختبر تمرين SQLite دون اتصال مجلد استعادة مستقلاً.",
        ),
        (
            "Verify stored events and evidence after a recovery.",
            "تحقّق من الأحداث والأدلة بعد الاستعادة.",
        ),
        (
            "Use a disposable SQLite lab only. Record Events total and receipt.txt SHA-256. Wait for all imports, stop the service and check SENTINEL_DATA points to this lab with DATABASE_URL unset.",
            "استخدم مختبر SQLite مؤقتاً فقط. سجّل المجموع وبصمة receipt.txt. انتظر اكتمال المهام وأوقف الخدمة وتأكد من أن SENTINEL_DATA يشير للمختبر وأن DATABASE_URL غير مضبوط.",
        ),
        (
            "Run the commands individually from the project root with new paths. Stop on any error. Sign in to the restored copy and verify the receipt.",
            "شغّل الأوامر منفردة من جذر المشروع بمسارات جديدة وتوقف عند أي خطأ. سجّل الدخول في النسخة المستعادة وتحقق من الإيصال.",
        ),
        (
            "What must be supplied beyond the source code?",
            "ما المطلوب بالإضافة إلى الشيفرة المصدرية؟",
        ),
        (
            "The backup includes database and evidence bytes. Choose unused destinations.",
            "تتضمن النسخة قاعدة البيانات وبايتات الأدلة. استخدم وجهات غير موجودة.",
        ),
        (
            "The restored lab has the original event total and matching receipt digest. The audit check succeeds.",
            "يحتفظ المختبر المستعاد بمجموع الأحداث والبصمة نفسها وينجح فحص التدقيق.",
        ),
        (
            "A source archive cannot replace private data, credentials or separately managed signing keys.",
            "لا يعوّض أرشيف المصدر البيانات الخاصة أو معلومات الدخول أو مفاتيح التوقيع المدارة منفصلة.",
        ),
        (
            "Compare both counts and digests and record audit_valid before stopping the restored service.",
            "قارن العددين والبصمتين وسجّل audit_valid قبل إيقاف الخدمة المستعادة.",
        ),
        commands=(
            'SENTINEL_DATA="${SENTINEL_DATA:?}" uv run --frozen cyber-sentinel backup ../lab-snapshot',
            "uv run --frozen cyber-sentinel restore ../lab-snapshot ../lab-restored",
            "SENTINEL_DATA=../lab-restored uv run --frozen cyber-sentinel status",
            "SENTINEL_DATA=../lab-restored uv run --frozen cyber-sentinel serve",
        ),
    ),
    card(
        3,
        MID,
        ("A transfer threshold", "عتبة حجم النقل"),
        (
            "Synthetic network observations contain volume and port metadata.",
            "تتضمن سجلات الشبكة التدريبية حجم النقل والمنفذ.",
        ),
        ("Validate both conditions of CS-007.", "تحقّق من شرطي CS-007."),
        (
            "Search Events for event_type:network and open a training event with destination port 55000.",
            "ابحث في الأحداث عن event_type:network وافتح حدثاً تدريبياً بمنفذ وجهة 55000.",
        ),
        (
            "Follow its alert. Compare bytes_out and destination_port to the rule description.",
            "تتبّع تنبيهه وقارن bytes_out وdestination_port بوصف القاعدة.",
        ),
        ("Which fields cross the two thresholds?", "أي حقلين يتجاوزان العتبتين؟"),
        (
            "Byte counts describe volume. Compare a single event with its own alert.",
            "تعبّر البايتات عن الحجم. قارن حدثاً منفرداً بتنبيهه.",
        ),
        (
            "The event reports 1,500,000 outbound bytes and port 55000, over 1,000,000 and 49152 respectively.",
            "يسجّل الحدث 1,500,000 بايت صادرة والمنفذ 55000 ويتجاوز العتبتين 1,000,000 و49152.",
        ),
        (
            "Metadata does not identify the transferred content or its authorization.",
            "لا تحدّد البيانات الوصفية محتوى النقل أو التصريح به.",
        ),
        (
            "List both fields, the threshold pair and one plausible scheduled task.",
            "اذكر الحقلين والعتبتين ومهمة مجدولة محتملة.",
        ),
    ),
    card(
        5,
        BASIC,
        ("Reported configuration", "الإعدادات المبلّغ عنها"),
        (
            "An owner reports a current firewall and pending updates.",
            "أبلغ مسؤول عن جدار حماية مفعّل وتحديثات معلقة.",
        ),
        (
            "Interpret a configuration review based on supplied answers.",
            "فسّر مراجعة إعدادات مبنية على إجابات مُدخلة.",
        ),
        (
            "In Settings → Configuration reviews create a review with source Lab statement, firewall enabled and updates pending.",
            "أنشئ مراجعة إعدادات في الإعدادات بمصدر Lab statement وجدار حماية مفعّل وتحديثات معلقة.",
        ),
        (
            "Leave other controls empty. Open the saved review and compare expected and reported values.",
            "اترك بقية الضوابط فارغة وافتح المراجعة المحفوظة وقارن المتوقع بالمبلّغ عنه.",
        ),
        ("Which control receives higher priority?", "أي ضابط يحصل على أولوية أعلى؟"),
        ("Count only answered controls.", "احسب الضوابط التي أُجيب عنها فقط."),
        (
            "The firewall result is informational. Pending updates receive high priority. Two results are stored.",
            "نتيجة جدار الحماية معلوماتية والتحديثات المعلقة عالية الأولوية. تُحفظ نتيجتان.",
        ),
        (
            "These answers cannot verify actual device configuration.",
            "لا تؤكد هذه الإجابات إعدادات الجهاز الفعلية.",
        ),
        (
            "Report both priorities and request an independent update record.",
            "اذكر الأولويتين واطلب سجل تحديث مستقلاً.",
        ),
    ),
    card(
        1,
        MID,
        ("Preview a Sigma selection", "معاينة اختيار Sigma"),
        (
            "A bundled rule targets failed SSH sign-ins in the synthetic generator.",
            "تستهدف قاعدة مرفقة إخفاقات دخول SSH في البيانات المولّدة.",
        ),
        (
            "Understand the dataset used by rule preview.",
            "افهم مجموعة البيانات المستخدمة في معاينة القاعدة.",
        ),
        (
            "As administrator open Import rule in Detection rules. Choose Sigma and paste sample-data/log-sigma.yml. Enter CYBER SENTINEL and MIT.",
            "كمدير افتح استيراد قاعدة في قواعد الكشف واختر Sigma والصق sample-data/log-sigma.yml وأدخل CYBER SENTINEL وMIT.",
        ),
        (
            "Choose Preview only. Compare synthetic_matches with the lab-user sign-in groups and inspect an example.",
            "اختر المعاينة فقط. قارن synthetic_matches بمجموعات دخول lab-user وافحص مثالاً.",
        ),
        (
            "Does preview count the contents of sample-data/log-ssh.txt?",
            "هل تحسب المعاينة محتوى sample-data/log-ssh.txt؟",
        ),
        (
            "The generator repeats a five-failure group every three hours for 24 hours.",
            "يكرّر المولّد مجموعة من خمس حالات فشل كل ثلاث ساعات على مدى 24 ساعة.",
        ),
        (
            "Eight groups of five match the preview selection. The separate SSH file contains only five failures.",
            "تطابق المعاينة ثماني مجموعات من خمس حالات. يحتوي ملف SSH المنفصل على خمس محاولات فاشلة فقط.",
        ),
        (
            "One preview cannot measure field accuracy or full Sigma compatibility.",
            "معاينة واحدة لا تقيس الدقة الميدانية أو التوافق الكامل مع Sigma.",
        ),
        (
            "Explain the two counts and leave the preview unsaved.",
            "فسّر العددين وأغلق المعاينة دون حفظ القاعدة.",
        ),
    ),
    card(
        4,
        MID,
        ("An inactive observable", "مؤشر مستورد غير نشط"),
        (
            "A small STIX bundle references an address already present in the lab.",
            "تشير حزمة STIX صغيرة إلى عنوان موجود مسبقاً في المختبر.",
        ),
        (
            "Check the review state of newly imported intelligence.",
            "تحقّق من حالة مراجعة المؤشرات المستوردة حديثاً.",
        ),
        (
            "Import the attached JSON under Threat intelligence → CSV / JSON / STIX. Find 203.0.113.45.",
            "استورد JSON المرفق من استخبارات التهديدات عبر CSV / JSON / STIX وابحث عن 203.0.113.45.",
        ),
        (
            "Leave the indicator inactive. Compare that value with event source_ip and the active 192.0.2.99 example.",
            "اترك المؤشر غير نشط وقارن قيمته بحقل source_ip وبالمثال النشط 192.0.2.99.",
        ),
        (
            "Is the new address eligible for a CS-006 match?",
            "هل العنوان الجديد مؤهل لمطابقة CS-006؟",
        ),
        (
            "An observable is a value that needs review before activation.",
            "القيمة المرصودة تحتاج مراجعة قبل التفعيل.",
        ),
        (
            "The imported indicator starts inactive with confidence zero despite matching an observed address.",
            "يبدأ المؤشر المستورد غير نشط بثقة صفر رغم تطابقه مع عنوان مرصود.",
        ),
        (
            "An observed address alone provides no trust assessment or basis for attribution.",
            "العنوان المرصود وحده لا يحدد الثقة أو الجهة المسؤولة.",
        ),
        (
            "Record the STIX source ID, status, confidence and a matching event ID.",
            "سجّل معرّف مصدر STIX والحالة والثقة ورقم حدث يحمل العنوان.",
        ),
        files=(
            (
                "training.stix.json",
                json.dumps(
                    {
                        "type": "bundle",
                        "id": "bundle--1053c941-b937-4cab-9bb2-e01b416861d1",
                        "objects": [
                            {
                                "type": "ipv4-addr",
                                "spec_version": "2.1",
                                "value": "203.0.113.45",
                                "id": "ipv4-addr--4e32212e-b5c9-50e9-b653-82cbcd673ef1",
                            }
                        ],
                    }
                ),
            ),
        ),
    ),
)
