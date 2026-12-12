import { BookOpenText, Lightbulb } from 'lucide-react'
import { useT, type Lang } from './lib'
import type { Page } from './pages'

export const lessons: Record<Page, [string, string, string, string]> = {
  overview: [
    'Read the time window',
    'فهم المدة المحددة',
    'Select any point on the chart to inspect that interval. Event counts use occurrence time. Alerts use creation time. Active cases and registered assets cover the whole workspace.',
    'اختر نقطة على الرسم لفحص فترتها. تعتمد الأحداث وقت وقوعها والتنبيهات وقت إنشائها. تشمل الحوادث النشطة والأصول المسجلة كامل مساحة العمل.',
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
  if (
    ![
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
