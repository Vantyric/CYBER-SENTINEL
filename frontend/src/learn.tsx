import { BookOpenText, Lightbulb } from 'lucide-react'
import { fmt, severityName, useT, type Lang, type Row } from './lib'
import type { Page } from './pages'

export const lessons: Record<Page, [string, string, string, string]> = {
  overview: [
    'Read the time window',
    'فهم المدة المحددة',
    'Select any point on the chart to inspect that interval. Event counts use occurrence time. Alerts use creation time. Active cases reflect your access. Registered assets are shared.',
    'اختر نقطة على الرسم لفحص فترتها. تعتمد الأحداث وقت وقوعها والتنبيهات وقت إنشائها. تقتصر الحوادث النشطة على صلاحيتك والأصول المسجلة مشتركة.',
  ],
  events: [
    'From input to observation',
    'من الملف إلى الحدث',
    'The parser maps each record to UTC fields and a fingerprint. Try host:auth-01 and compare occurrence time with ingestion time. Review rejected rows before relying on totals.',
    'يحوّل المحلل السجلات إلى حقول بتوقيت UTC ويحسب بصماتها. جرّب host:auth-01 وقارن وقت الحدث بوقت الاستيراد وراجع السجلات المرفوضة.',
  ],
  alerts: [
    'Review the detection',
    'مراجعة الكشف',
    'Follow the rule and event IDs. Compare the host, account and time window. A match needs context before escalation. Record a reason for a priority change.',
    'تتبّع أرقام القاعدة والأحداث وقارن الجهاز والحساب والمدة. تحقّق من السياق قبل التصعيد وسجّل سبب تغيير الأولوية.',
  ],
  incidents: [
    'Reconstruct a case',
    'إعادة بناء الحادثة',
    'Link alerts to a single case to deduplicate shared evidence. Inspect the timeline and record a decision separately from what the data shows. No endpoint action is taken.',
    'اربط التنبيهات بحادثة واحدة لتجميع الأدلة المشتركة. راجع التسلسل الزمني وميّز القرار عن الوقائع. لا يُنفذ أي إجراء على الأجهزة.',
  ],
  hunts: [
    'Test a hypothesis',
    'اختبار فرضية',
    'Run a saved search and inspect its filters. Check whether the time window could exclude evidence. Promote only reviewed matching event IDs to a case.',
    'شغّل بحثاً محفوظاً وتحقق من المرشحات والمدة. حوّل أرقام الأحداث المطابقة التي راجعتها فقط إلى حادثة.',
  ],
  network: [
    'Reconstruct traffic',
    'إعادة بناء الحركة',
    'Select an endpoint in the graph to isolate its flows. TCP gaps mean bytes were missing from the capture. Compare sequence overlaps before trusting reconstructed metadata.',
    'اختر طرفاً في الرسم لعزل تدفقاته. تشير فجوات TCP إلى بيانات مفقودة في التسجيل. راجع التداخل قبل اعتماد البيانات المعاد بناؤها.',
  ],
  indicators: [
    'Test an observable',
    'فحص مؤشر',
    'Check source, confidence and expiry before activating an indicator. Review exact matches and run the detection rules again. The application never visits indicator URLs.',
    'تحقق من المصدر والثقة والصلاحية قبل تفعيل المؤشر. راجع المطابقات وشغّل القواعد مجدداً. لا يفتح التطبيق الروابط المرصودة.',
  ],
  evidence: [
    'Check the chain',
    'فحص سجل الحيازة',
    'Verify the file and compare its SHA-256 with an independently held receipt. Export the custody manifest. Anyone controlling the database could rewrite an unsigned chain.',
    'تحقق من الملف وقارن بصمته بإيصال محفوظ مستقلاً. صدّر سجل الحيازة. من يتحكم بقاعدة البيانات قد يعيد كتابة سلسلة غير موقعة.',
  ],
  files: [
    'Interpret a static match',
    'تفسير نتائج الفحص الساكن',
    'Review file headers, entropy and YARA matches together. High entropy can be normal in compressed files. The scanner never runs the uploaded sample.',
    'قارن الترويسة والإنتروبي ومطابقات YARA. قد تكون الإنتروبي عالية في الملفات المضغوطة. لا يُشغّل الفاحص العينة المرفوعة.',
  ],
  rules: [
    'Explain the rule',
    'تفسير القاعدة',
    'Preview a Sigma selection on synthetic events or a YARA literal on harmless text. Check the supported syntax, source and license. Compare expected matches with actual results.',
    'عاين قاعدة Sigma على أحداث تدريبية أو اختبر YARA على نص آمن. راجع الصيغة والمصدر والترخيص وقارن النتيجة بالتوقع.',
  ],
  assets: [
    'Check source freshness',
    'فحص حداثة المصدر',
    'Compare each asset’s registered sources with its latest recorded event. A delay may mean ingestion is late. Registration alone gives no proof of live connectivity.',
    'قارن المصادر المسجّلة مع أحدث حدث. قد يعني التأخير بطء الاستيراد. تسجيل الجهاز لا يثبت اتصاله الآن.',
  ],
  reports: [
    'Review before sharing',
    'مراجعة التقرير قبل مشاركته',
    'A report captures a point in time. Check its scope, target ID and evidence references. Verify evidence again when needed and read free text for private details before export.',
    'التقرير لقطة زمنية. تحقق من النطاق ورقم السجل ومراجع الأدلة. أعد فحص الأدلة عند الحاجة وراجع خصوصية النصوص قبل التصدير.',
  ],
  lab: [
    'Practice an investigation',
    'التدرب على تحقيق',
    'Select a scenario, write down what you expect to find, and follow the linked records. Compare your reasoning with the reference answer only after reviewing the evidence.',
    'اختر تمريناً وسجّل ما تتوقعه ثم تتبّع السجلات المرتبطة. قارن تفسيرك بالإجابة المرجعية بعد مراجعة الأدلة.',
  ],
  settings: [
    'Review access and changes',
    'مراجعة الصلاحيات والتغييرات',
    'Roles are checked on the server. Check import attempts for rejected records and the audit trail for changes. Configuration reviews use reported settings only.',
    'يتحقق الخادم من الأدوار. راجع محاولات الاستيراد والسجلات المرفوضة والتغييرات. تعتمد مراجعة الإعدادات على البيانات المبلّغ عنها فقط.',
  ],
}
export function Lesson({ page }: { page: Page }) {
  const [en, ar, more, details] = lessons[page],
    t = useT()
  return (
    <section className="lesson" aria-label={t('Learning mode', 'وضع التعلّم')}>
      <Lightbulb />
      <div>
        <h2>{t(en, ar)}</h2>
        <p>{t(more, details)}</p>
      </div>
    </section>
  )
}
export function LearnButton({ enabled, toggle }: { enabled: boolean; toggle: () => void }) {
  const t = useT()
  return (
    <button
      className="learn icon"
      aria-label={t('Learning mode', 'وضع التعلّم')}
      title={t('Learning mode', 'وضع التعلّم')}
      aria-pressed={enabled}
      onClick={toggle}
    >
      <BookOpenText />
    </button>
  )
}
const arValues: Record<string, string> = {
  open: 'مفتوح',
  created: 'إنشاء',
  event: 'حدث',
  alert: 'تنبيه',
  hunt: 'بحث محفوظ',
  incident: 'حادثة',
  update: 'تحديث',
  decision: 'قرار',
  note: 'ملاحظة',
  owner: 'المسؤول',
  title: 'العنوان',
  description: 'الوصف',
  tasks: 'المهام',
  lessons: 'الدروس المستفادة',
  actions: 'الإجراءات',
  completed_tasks: 'المهام المكتملة',
  severity: 'الخطورة',
  status: 'الحالة',
  receive: 'استلام',
  verify: 'تحقق',
  transfer: 'نقل',
  'verify.True': 'نجح التحقق',
  'verify.False': 'فشل التحقق',
  'incident.access': 'تعديل صلاحيات الحادثة',
  'evidence.signature': 'توقيع دليل',
  'evidence.add': 'إضافة دليل',
  'evidence.transfer': 'نقل الحيازة',
  'lab.seed': 'تحميل بيانات المختبر',
  'login.failed': 'فشل الدخول',
  login: 'دخول',
  logout: 'خروج',
  initialize: 'تهيئة',
  rescan: 'إعادة الفحص',
  'password.changed': 'تغيير كلمة المرور',
  'alerts.batch': 'تحديث جماعي للتنبيهات',
  'alert.evidence_enriched': 'إضافة أدلة داعمة للتنبيه',
  'incident.evidence_enriched': 'إضافة أدلة داعمة للحادثة',
  'hunt.promoted': 'إنشاء حادثة من بحث',
  'indicator.import': 'استيراد مؤشرات',
  'Last observation only': 'آخر مشاهدة فقط',
  'Never observed': 'لم تُرصد أحداث',
  'Requires analyst review': 'يحتاج إلى مراجعة المحلل',
  'Single record': 'سجل واحد',
  '24 hours and inventory': 'آخر 24 ساعة والجرد',
  'Latest 5 captures': 'أحدث خمس عمليات التقاط',
  'Latest 50 records': 'أحدث 50 سجلاً',
  'Verify times and source provenance before escalation.':
    'تحقّق من الأوقات وأصل المصدر قبل التصعيد.',
  'Local observations only. Redacted fields omitted.':
    'مشاهدات محلية فقط. استُبعدت الحقول المحجوبة.',
  'Brute Force': 'تخمين متكرر',
  'Valid Accounts': 'حسابات صالحة',
  'Account Manipulation': 'تعديل الحسابات',
  'Credential Access': 'الوصول إلى بيانات الدخول',
  'Initial Access': 'الوصول الأولي',
  Persistence: 'الاستمرارية',
  cumulative: 'متراكمة',
  hash: 'بصمة',
  domain: 'اسم نطاق',
  url: 'رابط URL',
  ip: 'عنوان IP',
  Beginner: 'مبتدئ',
  Intermediate: 'متوسط',
  Advanced: 'متقدم',
  'Confirm firewall policy': 'تحقّق من سياسة جدار الحماية',
  'Review patch records': 'راجع سجلات التحديثات',
  'Review privileged remote access': 'راجع الوصول البعيد ذي الامتيازات',
  'Review second factor enrollment': 'راجع تسجيل عامل التحقق الثاني',
  'Review write permissions': 'راجع أذونات الكتابة',
  'Review the approved service inventory': 'راجع قائمة الخدمات المعتمدة',
  New: 'جديد',
  Acknowledged: 'تم الاستلام',
  Investigating: 'قيد التحقيق',
  Investigation: 'التحقيق',
  Escalated: 'مُصعّد',
  Resolved: 'تمت المعالجة',
  'False Positive': 'إنذار خاطئ',
  Triage: 'الفرز',
  'Containment Planning': 'تخطيط الاحتواء',
  'Remediation Planning': 'تخطيط المعالجة',
  Recovery: 'الاستعادة',
  Closed: 'مغلقة',
  Reviewed: 'تمت المراجعة',
  active: 'نشط',
  inactive: 'غير نشط',
  enabled: 'مفعّل',
  disabled: 'معطّل',
  true: 'نعم',
  false: 'لا',
  yes: 'نعم',
  no: 'لا',
  current: 'محدّث',
  pending: 'معلّق',
  completed: 'مكتمل',
  failed: 'فشل',
  partial: 'مكتمل مع سجلات مرفوضة',
  queued: 'في الانتظار',
  running: 'قيد التنفيذ',
  parsing: 'قراءة السجلات',
  normalizing: 'توحيد الحقول',
  storing: 'حفظ البيانات',
  detecting: 'فحص القواعد',
  cancelling: 'طُلب الإلغاء',
  cancelled: 'أُلغي',
  Administrator: 'مدير النظام',
  Viewer: 'مشاهد',
  'SOC Analyst': 'محلل العمليات الأمنية',
  'Incident Responder': 'مسؤول الاستجابة',
  'Digital Forensics Analyst': 'محلل الأدلة الرقمية',
  'Threat Intelligence Analyst': 'محلل استخبارات التهديدات',
  builtin: 'مدمجة',
  auto: 'تلقائي',
  firewall: 'جدار الحماية',
  sigma: 'Sigma',
  yara: 'YARA',
  assets: 'الأصول',
  reviews: 'المراجعات',
  users: 'الحسابات',
  hunts: 'البحوث المحفوظة',
  reports: 'التقارير',
  windows: 'سجلات ويندوز المصدّرة',
  evtx: 'ملفات EVTX الأصلية',
  overview: 'نظرة عامة',
  alerts: 'التنبيهات',
  incidents: 'الحوادث',
  events: 'الأحداث',
  indicators: 'المؤشرات',
  files: 'الملفات',
  evidence: 'الأدلة',
  rules: 'القواعد',
  network: 'الشبكة',
}
export function localValue(t: Lang, key: string, v: string) {
  if (['severity', 'criticality', 'priority'].includes(key)) return severityName(t, v)
  if (key === 'action') {
    const action =
      /^(alerts|incidents|files|network|indicators|assets|users|hunts|reports|rules|reviews)\.(create|update|add)$/.exec(
        v,
      )
    if (action)
      return t(v, (action[2] === 'update' ? 'تحديث' : 'إضافة') + ' · ' + arValues[action[1]])
  }
  if (
    ![
      'type',
      'action',
      'level',
      'monitoring',
      'confidence',
      'scope',
      'recommendation',
      'limitations',
      'technique_name',
      'tactic',
      'evidence_policy',
      'status',
      'stage',
      'role',
      'resource',
      'kind',
      'expected',
      'enabled',
      'format',
      'updates',
      'services_reviewed',
      'mfa',
      'ssh_root',
      'firewall',
      'public_write',
    ].includes(key)
  )
    return v
  const text = v === 'windows' ? 'Windows (export)' : v === 'evtx' ? 'Windows EVTX' : v
  return t(text, Object.hasOwn(arValues, v) ? arValues[v] : text)
}

const ruleNames: Record<string, string> = {
  'Repeated sign-in failures': 'تكرار محاولات الدخول الفاشلة',
  'Success after sign-in failures': 'دخول ناجح بعد محاولات فاشلة',
  'Unusual lab authentication': 'دخول غير معتاد في المختبر',
  'Sensitive account change': 'تغيير حساس في حساب',
  'Expected source silent': 'توقّف سجلات مصدر متوقع',
  'Local indicator match': 'مطابقة مؤشر محلي',
  'Large high-port transfer': 'نقل كبير إلى منفذ مرتفع',
  'Training file fingerprint': 'بصمة ملف تدريبي',
  'High-priority Suricata alert': 'تنبيه Suricata عالي الأولوية',
  'Security configuration change': 'تغيّر إعداد أمني',
  'Failures across accounts': 'محاولات فاشلة عبر حسابات متعددة',
  'Account change after sign-in': 'تعديل حساب بعد الدخول',
}
const rules: Record<string, string> = {
  'CS-001': 'خمس محاولات دخول فاشلة خلال خمس دقائق على جهاز واحد من عنوان مصدر واحد وللحساب نفسه.',
  'CS-002':
    'دخول ناجح سبقته ثلاث محاولات فاشلة على الأقل خلال عشر دقائق للجهاز وعنوان المصدر والحساب نفسها.',
  'CS-003': 'يحمل حدث تدريبي علامة دخول غير معتاد بشكل صريح.',
  'CS-004': 'سُجّل إنشاء حساب أو إعادة ضبطه أو تعديله.',
  'CS-005': 'مضت أكثر من ساعة على آخر حدث مرصود من جهاز متوقع الإرسال.',
  'CS-006': 'يطابق أحد حقول الحدث مؤشراً محلياً نشطاً لم تنتهِ صلاحيته.',
  'CS-007': 'نُقل مليون بايت على الأقل إلى منفذ ديناميكي رقمه 49152 أو أعلى.',
  'CS-008': 'تطابق بصمة SHA-256 علامة الاختبار الآمنة CYBER SENTINEL TEST.',
  'CS-009': 'صنّف Suricata التنبيه بدرجة خطورة عالية أو حرجة.',
  'CS-010': 'سُجّل تغيير في سياسة أو إعداد أمني.',
  'CS-011':
    'فشل الدخول لثلاثة حسابات مختلفة من عميل واحد إلى الجهاز نفسه خلال دقيقتين. راجع احتمال مشاركة العميل.',
  'CS-012':
    'حدث تعديل للحساب بعد الدخول على الجهاز نفسه خلال خمس عشرة دقيقة. راجع الموافقة بشكل مستقل، فالتقارب الزمني لا يحدّد هوية المنفذ.',
}

export function ruleTitle(t: Lang, name: string) {
  return t(name, Object.hasOwn(ruleNames, name) ? ruleNames[name] : name)
}

// Use this display copy only when rendering. The original row drives edits, JSON and export.
export function displayRow(t: Lang, row: Row): Row {
  if (row.lesson && row.ar && t('en', 'ar') === 'ar') return { ...row, ...row.ar }
  const code = String(row.kind === 'builtin' ? row.id : row.rule_id)
  if (!Object.hasOwn(rules, code)) return row
  const key = row.kind === 'builtin' ? 'description' : 'reason'
  const more = fmt(row[key]).split(code === 'CS-005' ? 'Last event: ' : 'Matched ')[1]
  const context = more && ['CS-005', 'CS-006'].includes(code) ? ' · ' + more : ''
  return {
    ...row,
    title: ruleTitle(t, fmt(row.title)),
    [key]: t(fmt(row[key]), rules[code] + context),
  }
}

export function reportSummary(t: Lang, row: Row) {
  const original = fmt(row.summary ?? row.scope)
  const data = row.data as Row
  if (!data) return original
  if (row.resource === 'overview')
    return t(
      original,
      `${data.period} حدثاً خلال 24 ساعة و${data.open} تنبيهاً مفتوحاً و${data.active} حوادث نشطة ضمن نطاق التقرير.`,
    )
  if (!row.target_id) {
    const page = (data.catalog ?? data) as { items?: unknown[]; total?: number }
    if (!page?.items) return original
    return t(
      original,
      `يتضمن التقرير ${page.items.length} من أصل ${page.total} ضمن ${localValue(t, 'resource', fmt(row.resource))}.`,
    )
  }
  if (row.resource === 'incidents') {
    const count = (key: string) => (data[key] as unknown[] | undefined)?.length ?? 0
    return t(
      original,
      `${data.title} · ${localValue(t, 'status', String(data.status))} · أحداث ${count('event_ids')} · تنبيهات ${count('alert_ids')} · نسخ أدلة ${count('evidence')}`,
    )
  }
  if (row.resource === 'alerts') return fmt(displayRow(t, data).reason ?? original)
  if (row.resource === 'files')
    return t(
      original,
      `${data.type} · ${data.size} بايت · مطابقات ${(data.matches as unknown[])?.length ?? 0}`,
    )
  if (row.resource === 'network')
    return t(
      original,
      `${data.packet_count} حزمة خلال ${data.duration} ثانية · تدفقات ${(data.flows as unknown[])?.length ?? 0}`,
    )
  if (row.resource === 'rules')
    return t(original, original.replace(' stored alerts.', ' تنبيهاً محفوظاً.'))
  return t(
    original,
    `${localValue(t, 'resource', fmt(row.resource))} #${row.target_id} · ${fmt(data.created_at)}`,
  )
}
