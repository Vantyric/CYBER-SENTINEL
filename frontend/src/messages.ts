import type { Lang } from './lib'

// Only server diagnostics pass through this dictionary. Never run it on uploaded text.
const arabic: Record<string, string> = {
  'Invalid credentials': 'تحقّق من اسم المستخدم وكلمة المرور.',
  'Check current password': 'تحقّق من كلمة المرور الحالية.',
  'Sign in required': 'يلزم تسجيل الدخول.',
  'Use 12–128 characters': 'استخدم من 12 إلى 128 حرفاً.',
  'Invalid username': 'استخدم من حرفين إلى 64 حرفاً لاتينياً أو رقماً أو إحدى العلامات . _ -',
  'Try again in one minute': 'أعد المحاولة بعد دقيقة.',
  'Cannot modify your own role or access': 'لا يمكنك تغيير دورك أو صلاحية دخولك بنفسك.',
  'Administrator required': 'يتطلب هذا الإجراء صلاحيات مدير النظام.',
  'Insufficient role': 'دورك لا يسمح بهذا الإجراء.',
  'Restricted material': 'المادة مقيّدة الصلاحيات.',
  'Import history restricted': 'سجل الاستيراد مقيّد الصلاحيات.',
  'Unknown resource': 'المورد غير معروف.',
  'Read only': 'للقراءة فقط.',
  'Origin denied': 'رُفض مصدر الطلب.',
  'Record unavailable': 'السجل غير متاح لهذا الحساب.',
  'Failed to fetch': 'تعذّر الاتصال بالخادم. تحقّق من تشغيله ثم أعد المحاولة.',
  'Load failed': 'تعذّر تحميل البيانات من الخادم.',
  'NetworkError when attempting to fetch resource.': 'تعثّر الاتصال بالخادم.',
  'Storage unavailable': 'التخزين غير متاح. راجع تشغيل قاعدة البيانات ومساحة القرص.',
  'Only the case manager or an administrator can manage access':
    'يدير الوصول مدير الحادثة أو مدير النظام فقط.',
  'Choose an enabled case manager': 'اختر حساباً مفعّلاً يملك صلاحية إدارة الحوادث.',
  'Choose an editor with case or evidence permissions':
    'اختر محرّراً له صلاحية تعديل الحوادث أو الأدلة.',
  'Use each username only once': 'استخدم اسم كل حساب مرة واحدة فقط.',
  'Check the exact usernames and account status':
    'تحقّق من كتابة أسماء المستخدمين بدقة ومن تفعيل حساباتهم.',
  'Alert already linked': 'التنبيه مرتبط بحادثة أخرى.',
  'Cannot rename a host with recorded observations': 'لا يمكن تغيير اسم جهاز له أحداث مسجّلة.',
  'Case and source required': 'حدّد رقم الحادثة ومصدر الدليل.',
  'Use an empty workspace for training': 'استخدم مساحة عمل فارغة للتدريب كي تبقى بياناتك منفصلة.',
  'Unrecognized training set. Start a fresh isolated lab':
    'لم يُتعرّف على مجموعة التمارين. ابدأ مختبراً معزولاً جديداً.',
  'No recognized reported settings': 'اختر إعداداً واحداً على الأقل للمراجعة.',
  'Empty name': 'لا يمكن ترك الاسم فارغاً.',
  'Unknown severity': 'درجة الخطورة غير معروفة.',
  'Unknown role': 'الدور غير معروف.',
  'Unknown state': 'الحالة غير معروفة.',
  'Unknown task': 'توجد مهمة مكتملة خارج قائمة المهام.',
  'Task names must be unique': 'استخدم اسماً مختلفاً لكل مهمة.',
  'Invalid status': 'الحالة غير صالحة.',
  'Invalid hours': 'أدخل عدد ساعات بين 1 و87600.',
  'Invalid target ID': 'رقم السجل غير صالح.',
  'Overview does not use a target ID': 'اترك رقم السجل فارغاً للنظرة العامة.',
  'Unsupported report': 'نوع التقرير غير مدعوم.',
  'Expected boolean': 'اختر نعم أو لا.',
  'Expected list of short strings':
    'استخدم قائمة لا تتجاوز 100 عنصر نصي، بطول لا يتجاوز 512 حرفاً للعنصر.',
  'Invalid text field': 'راجع الحقل النصي وحدّ الطول البالغ 4096 حرفاً.',
  'Outside allowed range': 'القيمة خارج النطاق المسموح.',
  'Supply up to 100 identifiers': 'حدّد حتى 100 معرّف.',
  'Search too long': 'استخدم حتى 12 عبارة بحث و400 حرف.',
  'Use at most twelve search terms': 'استخدم حتى 12 عبارة بحث.',
  'Time zone required': 'حدّد المنطقة الزمنية، مثل Z للتوقيت العالمي.',
  'Time window is reversed': 'يجب أن تسبق بداية الفترة نهايتها.',
  'Invalid time window': 'الفترة الزمنية غير صالحة.',
  'Select at least one result': 'اختر نتيجة واحدة على الأقل.',
  'Selection no longer matches saved hunt': 'لم تعد العناصر المختارة تطابق البحث المحفوظ.',
  'Unknown indicator type': 'نوع المؤشر غير معروف.',
  'Invalid domain': 'اسم النطاق غير صالح.',
  'Invalid digest': 'البصمة غير صالحة.',
  'Use URL without credentials, query or fragment':
    'استخدم رابطاً خالياً من بيانات الدخول والاستعلام والجزء بعد علامة #.',
  'Indicator file exceeds 1 MiB': 'يتجاوز ملف المؤشرات 1 MiB.',
  'Use 1–1000 records': 'استخدم بين سجل واحد و1000 سجل.',
  'Expected integer confidence between 0 and 100': 'أدخل مستوى ثقة صحيحاً بين 0 و100.',
  'Upload 1 byte to 8 MiB': 'اختر ملفاً من بايت واحد إلى 8 MiB.',
  'Provide a nonempty file of up to 8 MiB': 'اختر ملفاً غير فارغ لا يتجاوز 8 MiB.',
  'Expected a PCAP or PCAPNG capture': 'اختر ملف التقاط PCAP أو PCAPNG.',
  'Expected a classic PCAP capture': 'اختر ملف التقاط PCAP تقليدياً.',
  'Only classic PCAP 2.4 Ethernet and raw IP are supported':
    'يدعم PCAP التقليدي 2.4 إطارات Ethernet وحزم IP الخام فقط.',
  'Invalid or unsupported PCAPNG block or timestamp': 'كتلة أو وقت PCAPNG غير صالح أو غير مدعوم.',
  'Invalid PCAP length or time': 'طول سجل PCAP أو وقته غير صالح.',
  'Incomplete PCAP record': 'سجل PCAP غير مكتمل.',
  'Capture exceeds 10,000 packets': 'يتجاوز الالتقاط 10,000 حزمة.',
  'Saved import unavailable. Check local storage': 'تعذّر حفظ الاستيراد. راجع التخزين المحلي.',
  'Import already finished. Refresh its result': 'اكتمل الاستيراد. حدّث النتيجة.',
  'Import job unavailable': 'مهمة الاستيراد غير متاحة.',
  'Import owner unavailable': 'حساب صاحب المهمة غير متاح.',
  'Import service is stopping': 'يجري إيقاف خدمة الاستيراد.',
  'Cancellation was not saved. Check storage and retry':
    'لم يُحفظ الإلغاء. راجع التخزين ثم أعد المحاولة.',
  'Import status unavailable': 'حالة الاستيراد غير متاحة.',
  'Import failed': 'فشل الاستيراد.',
  'Unsupported format or file exceeds 10 MiB': 'الصيغة غير مدعومة أو الملف يتجاوز 10 MiB.',
  'Reduce active rule count or import size': 'قلّل عدد القواعد الفعّالة أو حجم الدفعة.',
  'Too many matches. Narrow rules or input': 'عدد المطابقات كبير. ضيّق القواعد أو قلّل حجم المدخلات.',
  'More than 20000 records': 'يتجاوز الملف 20,000 سجل.',
  'Too many lines': 'عدد الأسطر أكبر من الحد المسموح.',
  'EVTX processing timed out': 'انتهت مهلة معالجة EVTX.',
  'Invalid or incomplete EVTX header': 'ترويسة EVTX غير صالحة أو ناقصة.',
  'Unreadable or empty EVTX, check record structure and checksums':
    'ملف EVTX فارغ أو غير مقروء. تحقّق من بنية السجلات وبصماتها.',
  'Refresh the retention preview': 'حدّث معاينة الاحتفاظ.',
  'Retention blocked': 'تعذّر تنفيذ الإزالة. راجع الحجز والارتباطات والمهام الحالية.',
  'Recovery snapshot failed': 'تعذّر إنشاء نسخة الاستعادة.',
  'Retention days must be between 1 and 36500':
    'يجب أن تتراوح مدة الاحتفاظ بين يوم واحد و36500 يوم.',
  'Unsafe backup directory': 'مجلد النسخ الاحتياطي غير آمن.',
  'Unknown rule family': 'نوع القاعدة غير معروف.',
  'Unsupported Sigma field or modifier combination': 'تركيبة حقل Sigma ومعدّلاته غير مدعومة.',
  'Expected 1–16 literals without wildcards, escapes or nulls':
    'استخدم من قيمة إلى 16 قيمة حرفية دون محارف بدل أو إفلات أو قيم فارغة.',
  'Use 1 or all of a named prefix with a trailing star':
    'استخدم 1 أو all مع بادئة مسمّاة تنتهي بنجمة.',
  'Use at most 32 literal YARA rules of up to 1024 characters each':
    'استخدم حتى 32 قاعدة YARA حرفية بطول 1024 حرفاً لكل قاعدة كحد أقصى.',
  'YARA worker timed out': 'انتهت مهلة معالجة YARA.',
  'YARA worker unavailable or resource limit reached': 'معالج YARA غير متاح أو بلغ حد الموارد.',
  'Unsupported YARA. Use one unique rule, 1–8 ASCII literals of 4–128 bytes, and a single variable or any/all/N of them':
    'صيغة YARA غير مدعومة. استخدم قاعدة فريدة و1–8 نصوص ASCII من 4–128 بايت ومتغيّراً واحداً أو any/all/N of them.',
  'A rule must be UTF-8 text up to 16 KiB': 'اكتب القاعدة بترميز UTF-8 وبحجم لا يتجاوز 16 KiB.',
  'Invalid YAML': 'صيغة YAML غير صالحة.',
  'Duplicate key': 'مفتاح مكرّر.',
  'Invalid rule metadata': 'بيانات القاعدة الوصفية غير صالحة.',
  'Rule is too complex': 'تجاوزت القاعدة حد التعقيد المسموح.',
  'Unsupported rule property': 'خاصية القاعدة غير مدعومة.',
  'Expected a single rule': 'أدخل قاعدة واحدة فقط.',
  'Aliases, anchors, tags and directives are unsupported':
    'الأسماء البديلة والمراسي والوسوم والتوجيهات غير مدعومة.',
  'Null characters are unsupported': 'محارف NUL غير مدعومة.',
  'Only selection names, parentheses, and/or/not are supported':
    'استخدم أسماء الاختيارات والأقواس والعوامل and وor وnot فقط.',
  'No matching selection prefix': 'لا توجد بادئة اختيار مطابقة.',
  'Unexpected condition operator': 'عامل شرط غير متوقع.',
  'Unclosed parenthesis': 'يوجد قوس غير مغلق.',
  'Expected a condition and 1–12 selections': 'أدخل شرطاً ومن اختيار واحد إلى 12 اختياراً.',
  'Condition needs a valid selection': 'يتطلب الشرط اختياراً صالحاً.',
  'Condition exceeds 64 tokens': 'يتجاوز الشرط 64 رمزاً.',
  'Expanded condition exceeds 120 instructions': 'يتجاوز الشرط بعد التوسيع 120 تعليمة.',
  'Expected named selection maps with 1–12 fields':
    'استخدم اختيارات مسمّاة لكل منها من حقل إلى 12 حقلاً.',
  'Expected a title up to 128 characters and a supported level':
    'استخدم عنواناً لا يتجاوز 128 حرفاً ومستوى مدعوماً.',
  'Use a selection map or 1–8 maps': 'استخدم خريطة اختيار أو قائمة من خريطة إلى 8 خرائط.',
  'Invalid IPv4 or IPv6 network': 'شبكة IPv4 أو IPv6 غير صالحة.',
  'Numeric comparisons require port or byte count and unsigned integers':
    'تتطلب المقارنة العددية منفذاً أو عدد بايتات وأعداداً صحيحة غير سالبة.',
  'all needs more than one value': 'يتطلب all أكثر من قيمة.',
  'logsource must be a map of product, service or category':
    'حدّد logsource كخريطة تتضمن product أو service أو category.',
  'cidr requires an IP field with a prefix length': 'يتطلب cidr حقل عنوان IP مع طول البادئة.',
  'exists requires a boolean': 'يتطلب exists قيمة منطقية.',
  'Unsupported STIX observable': 'نوع القيمة المرصودة في STIX غير مدعوم.',
  'Only a single supported equality test in brackets is accepted':
    'سيُقبل اختبار مساواة واحد مدعوم بين معقوفين فقط.',
  'Only unmarked, non-revoked simple STIX 2.1 objects are supported':
    'تُقبل كائنات STIX 2.1 البسيطة غير المسحوبة والخالية من قيود التعامل فقط.',
  'Expected a STIX bundle with 1–1,000 objects': 'اختر حزمة STIX تتضمن من كائن إلى 1000 كائن.',
  'Invalid typed STIX identifier': 'معرّف نوع STIX غير صالح.',
  'Expected STIX 2.1 pattern type': 'استخدم نوع نمط STIX 2.1.',
  'Expected STIX timestamp in UTC': 'استخدم توقيت UTC في STIX.',
  'Invalid STIX validity interval': 'فترة صلاحية STIX غير صالحة.',
  'Future validity is unsupported': 'صلاحية تبدأ في المستقبل غير مدعومة.',
  'Expected a simple observable value': 'استخدم قيمة مرصودة بسيطة.',
  'Expected supported STIX file hashes': 'استخدم بصمات ملفات مدعومة في STIX.',
  'File hash does not match its declared algorithm':
    'لا تتوافق البصمة مع الخوارزمية المعلنة للملف.',
  'Expected a supported domain': 'استخدم اسم نطاق مدعوماً.',
  'Unexpected IP family or zone': 'نوع عنوان IP أو نطاقه المحلي غير متوقع.',
  'More than 1,000 flattened observable values': 'تجاوز عدد القيم المرصودة 1000 بعد التحويل.',
  'Unsupported URL or private URL components': 'الرابط غير مدعوم أو يحتوي مكونات خاصة.',
  'Unsupported local indicator': 'المؤشر المحلي غير مدعوم.',
  'Use json, md, html or csv': 'اختر JSON أو MD أو HTML أو CSV.',
}

export function diagnostic(t: Lang, message: string) {
  if (Object.hasOwn(arabic, message)) return t(message, arabic[message])
  const field = /^Unsupported Sigma field or modifier: (.{1,64})$/.exec(message)
  if (field) return t(message, 'حقل أو معدّل Sigma غير مدعوم · ' + field[1])
  if (/^Invalid isoformat string: /.test(message))
    return t(message, 'راجع التاريخ والوقت بصيغة ISO 8601.')
  if (/does not appear to be an IPv4 or IPv6 address$/.test(message))
    return t(message, 'العنوان غير صالح بصيغة IPv4 أو IPv6.')
  const required =
    /^(title|username|reason|source|owner|note|decision|definition|host|value|resource|password) required$/.exec(
      message,
    )
  if (required) {
    const labels: Record<string, string> = {
      title: 'العنوان',
      username: 'اسم المستخدم',
      reason: 'سبب تغيير الخطورة',
      source: 'المصدر',
      owner: 'المسؤول',
      note: 'الملاحظة',
      decision: 'القرار',
      definition: 'التعريف',
      host: 'الجهاز',
      value: 'القيمة',
      resource: 'النطاق',
      password: 'كلمة المرور',
    }
    return t(message, 'أدخل ' + labels[required[1]] + '.')
  }
  return message
}
