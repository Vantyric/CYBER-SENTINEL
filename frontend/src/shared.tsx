import { displayRow, localValue } from './learn'
import { importMessage } from './importMessages'
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  Inbox,
  LoaderCircle,
  X,
} from 'lucide-react'
import { useLayoutEffect, useRef, type ReactNode } from 'react'
import { fmt, number, pretty, severityName, useT, type Row } from './lib'

export function Dialog({
  title,
  children,
  close,
  drawer = false,
  busy = false,
}: {
  title: string
  children: ReactNode
  close: () => void
  drawer?: boolean
  busy?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null),
    t = useT()
  useLayoutEffect(() => {
    const el = ref.current!
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog
      ref={ref}
      className={drawer ? 'drawer' : ''}
      onCancel={(e) => (busy ? e.preventDefault() : close())}
      aria-label={title}
      onClick={(e) => {
        if (!busy && e.target === ref.current) close()
      }}
    >
      <div className="dialog-body">
        <header>
          <h2>{title}</h2>
          <button className="icon" disabled={busy} onClick={close} aria-label={t('Close', 'إغلاق')}>
            <X />
          </button>
        </header>
        {children}
      </div>
    </dialog>
  )
}
export function State({ error, empty }: { error?: string; empty?: boolean }) {
  const t = useT()
  return (
    <div role={error ? 'alert' : 'status'} className="state">
      {error ? (
        <>
          <CircleAlert />
          {importMessage(t, error)}
        </>
      ) : empty ? (
        <>
          <Inbox />
          {t('No records in this view', 'لا توجد سجلات هنا')}
        </>
      ) : (
        <>
          <LoaderCircle className="spin" />
          {t('Loading…', 'جارٍ التحميل…')}
        </>
      )}
    </div>
  )
}
export function Severity({ value }: { value: string }) {
  const t = useT()
  return (
    <span className={'badge ' + value.toLowerCase()}>
      <i />
      {severityName(t, value)}
    </span>
  )
}
export function Table({
  items,
  fields,
  open,
}: {
  items: Row[]
  fields: string[]
  open?: (r: Row) => void
}) {
  const t = useT()
  if (!items.length) return <State empty />
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {fields.map((k) => (
              <th scope="col" key={k}>
                {label(t, k)}
              </th>
            ))}
            {open && <th aria-label={t('Details', 'تفاصيل')} />}
          </tr>
        </thead>
        <tbody>
          {items.map((r, i) => (
            <tr
              key={r.id ?? i}
              onClick={open ? () => open(r) : undefined}
              className={open ? 'clickable' : ''}
            >
              {fields.map((k, j) => {
                const v = fmt(displayRow(t, r)[k])
                const cell =
                  k === 'severity' || k === 'criticality' ? (
                    <Severity value={v} />
                  ) : k === 'status' ? (
                    <span className="status" data-state={v}>
                      {localValue(t, k, v)}
                    </span>
                  ) : k === 'enabled' || k === 'expected' ? (
                    r[k] ? (
                      t('Yes', 'نعم')
                    ) : (
                      t('No', 'لا')
                    )
                  ) : (
                    localValue(t, k, v)
                  )
                return (
                  <td
                    key={k}
                    title={v}
                    className={
                      [
                        'host',
                        'address',
                        'sha256',
                        'source_ip',
                        'destination_ip',
                        'value',
                      ].includes(k)
                        ? 'mono'
                        : ''
                    }
                  >
                    {j === 0 && open ? (
                      <button
                        className="plain"
                        onClick={(e) => {
                          e.stopPropagation()
                          open(r)
                        }}
                      >
                        <bdi>{cell}</bdi>
                      </button>
                    ) : (
                      <bdi>{cell}</bdi>
                    )}
                  </td>
                )
              })}
              {open && (
                <td>
                  <ArrowRight className="dir" />
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
export function Pages({
  page,
  total,
  set,
  limit = 25,
}: {
  page: number
  total: number
  set: (p: number) => void
  limit?: number
}) {
  const t = useT()
  return (
    <div className="pagination">
      <span role="status" aria-atomic="true" dir="ltr">
        {total && (page - 1) * limit < total ? (page - 1) * limit + 1 : 0}–
        {Math.min(total, page * limit)} / {number(total)}
      </span>
      <button
        className="icon"
        aria-label={t('Previous', 'السابق')}
        disabled={page === 1}
        onClick={() => set(page - 1)}
      >
        <ChevronLeft className="dir" />
      </button>
      <button
        className="icon"
        aria-label={t('Next', 'التالي')}
        disabled={page * limit >= total}
        onClick={() => set(page + 1)}
      >
        <ChevronRight className="dir" />
      </button>
    </div>
  )
}
const arabic: Record<string, string> = {
  lesson: 'التمرين',
  level: 'المستوى',
  matched: 'القواعد المطابقة في العينة المرتبطة',
  exhibit: 'رقم المعروض',
  control: 'الضابط',
  priority: 'الأولوية',
  reference: 'المرجع',
  results: 'النتائج',
  hold: 'حجز الاحتفاظ',
  rule_version: 'إصدار القاعدة',
  first_observed: 'أول حدث داعم',
  last_observed: 'آخر حدث داعم',
  evidence_policy: 'سياسة الأدلة',
  matched_event_ids: 'أرقام الأحداث عند آخر إضافة',
  matched_first_observed: 'بداية آخر مطابقة أضافت أدلة',
  matched_last_observed: 'نهاية آخر مطابقة أضافت أدلة',
  replay: 'نطاق الكشف',
  newer_evidence: 'توجد أدلة أحدث',
  duplicate_batch: 'دفعة مكررة',
  bytes_out: 'البايتات الصادرة',
  domain: 'النطاق',
  url: 'الرابط',
  parser: 'المحلل',
  hunt_id: 'رقم البحث المحفوظ',
  criteria: 'معايير البحث',
  total: 'المجموع',
  scenarios: 'التمارين',
  synthetic_matches: 'المطابقات التدريبية',
  updated: 'عُدّل',
  alert_id: 'رقم التنبيه',
  attempts: 'محاولات الاستيراد',
  imports: 'المصادر',
  users: 'المستخدمون',
  audit: 'التدقيق',
  reviews: 'المراجعات',
  elapsed_ms: 'المدة بالمللي ثانية',
  error: 'الخطأ',
  retry_of: 'إعادة محاولة',
  attempt_id: 'رقم المحاولة',
  stage: 'مرحلة المعالجة',
  processed: 'سجلات عولجت في المرحلة',
  cancel_requested: 'طُلب الإلغاء',
  background: 'مهمة في الخلفية',
  started_at: 'وقت البدء',
  finished_at: 'وقت الانتهاء',
  interrupted: 'انقطعت المعالجة',
  restarts: 'عدد مرات إعادة التشغيل',
  alerts: 'تنبيهات',
  errors: 'الأخطاء',
  parse_ms: 'القراءة بالمللي ثانية',
  insert_ms: 'الحفظ بالمللي ثانية',
  detect_ms: 'الكشف بالمللي ثانية',
  monitoring: 'المراقبة',
  open_alerts: 'تنبيهات مفتوحة',
  event_count: 'إجمالي الأحداث',
  related_ids: 'الأحداث المرتبطة',
  evidence_ids: 'الأدلة المرتبطة',
  incident_ids: 'الحوادث المرتبطة',
  hosts: 'الأجهزة',
  guide: 'الشرح',
  expected_results: 'النتائج المتوقعة',
  questions: 'الأسئلة',
  answers: 'الإجابات',
  success: 'معيار النجاح',
  summary: 'الملخص',
  references: 'المراجع',
  recommendation: 'التوصية',
  limitations: 'القيود',
  scope: 'النطاق',
  author: 'الكاتب',
  completed_tasks: 'المهام المكتملة',
  conditions: 'الشروط',
  state: 'الحالة',
  segments: 'الأجزاء',
  unique_bytes: 'بايت فريدة',
  gap_count: 'الفجوات',
  missing_bytes: 'بايت مفقودة',
  out_of_order: 'خارج الترتيب',
  overlap_bytes: 'بايت متداخلة',
  conflicting_bytes: 'بايت متعارضة',
  metadata: 'البيانات الوصفية',
  tcp_stream_count: 'تدفقات TCP',
  event_id: 'معرّف الحدث',
  file_hash: 'بصمة الملف',
  parser_version: 'إصدار المحلل',
  process_name: 'اسم العملية',
  fingerprint: 'البصمة',
  event_code: 'رمز الحدث',
  import_id: 'رقم الاستيراد',
  findings: 'نتائج الفحص',
  strings: 'النصوص',
  indicator_ids: 'المؤشرات',
  technique_name: 'اسم التقنية',
  tactic: 'التكتيك',
  minutes: 'الدقائق',
  reviewed_at: 'آخر مراجعة',
  hostname: 'اسم الجهاز',
  ids: 'أرقام التنبيهات',
  actions: 'إجراءات مقترحة',
  outcome: 'النتيجة',
  firewall: 'جدار الحماية',
  updates: 'التحديثات',
  ssh_root: 'دخول الجذر عبر SSH',
  mfa: 'التحقق المتعدد',
  services_reviewed: 'مراجعة الخدمات',
  public_write: 'الكتابة العامة',
  accepted: 'مقبول',
  rejected: 'مرفوض',
  duplicates: 'مكرّر',
  format: 'الصيغة',
  since: 'من',
  until: 'إلى',
  timeline: 'التسلسل الزمني',
  history: 'السجل',
  custody: 'الحيازة',
  valid: 'السلامة',
  source_sha256: 'بصمة المصدر',
  training: 'تدريب',
  ingestion_timestamp: 'وقت الاستيراد',
  id: 'الرقم',
  title: 'العنوان',
  description: 'الوصف',
  created_at: 'وقت التسجيل',
  timestamp: 'وقت الحدث',
  source_type: 'نوع المصدر',
  event_type: 'نوع الحدث',
  host: 'الجهاز',
  message: 'الرسالة',
  severity: 'الخطورة',
  status: 'الحالة',
  owner: 'المسؤول',
  source_ip: 'عنوان المصدر',
  destination_ip: 'عنوان الوجهة',
  source: 'المصدر',
  criticality: 'الأهمية',
  type: 'النوع',
  os: 'نظام التشغيل',
  address: 'العنوان',
  environment: 'البيئة',
  expected: 'متوقع',
  sources: 'المصادر',
  last_event: 'آخر حدث',
  name: 'الاسم',
  size: 'الحجم بالبايت',
  value: 'القيمة',
  confidence: 'الثقة',
  tags: 'الوسوم',
  expires_at: 'تاريخ الانتهاء',
  notes: 'ملاحظات',
  note: 'ملاحظة',
  reason: 'السبب',
  event_ids: 'أرقام الأحداث',
  alert_ids: 'أرقام التنبيهات',
  incident_id: 'رقم الحادثة',
  tasks: 'المهام',
  decision: 'قرار',
  lessons: 'الدروس',
  q: 'الاستعلام',
  hours: 'الساعات',
  version: 'الإصدار',
  enabled: 'مفعّل',
  kind: 'الصنف',
  definition: 'التعريف',
  license: 'الترخيص',
  technique: 'التقنية',
  capture_format: 'صيغة الالتقاط',
  interface_count: 'عدد الواجهات',
  interface: 'الواجهة',
  packet_count: 'عدد الحزم',
  duration: 'المدة',
  matches: 'التطابقات',
  entropy: 'الإنتروبي',
  role: 'الدور',
  username: 'المستخدم',
  password: 'كلمة المرور',
  current: 'كلمة المرور الحالية',
  resource: 'النطاق',
  target_id: 'رقم السجل',
  actor: 'المستخدم',
  action: 'الإجراء',
  target: 'الهدف',
  rule_id: 'رقم القاعدة',
  number: 'الرقم',
  destination: 'الوجهة',
  protocol: 'البروتوكول',
  source_port: 'منفذ المصدر',
  destination_port: 'منفذ الوجهة',
  packets: 'الحزم',
  bytes: 'بايت',
  time: 'الوقت',
  text: 'النص',
  answer: 'الإجابة',
  objective: 'الهدف',
  task: 'المهمة',
  steps: 'الخطوات',
  question: 'السؤال',
  report: 'التقرير',
  query: 'استعلام',
}
export function label(t: (e: string, a: string) => string, k: string) {
  const en: Record<string, string> = {
    matched_event_ids: 'Event IDs at last enrichment',
    matched_first_observed: 'First observation at last enrichment',
    matched_last_observed: 'Last observation at last enrichment',
    size: 'Size (bytes)',
    duration: 'Duration (s)',
    related_ids: 'Related events',
    attempt_id: 'Attempt ID',
    elapsed_ms: 'Time (ms)',
    tcp_stream_count: 'TCP streams',
    ids: 'Alert IDs',
    sha256: 'SHA-256',
    source_ip: 'Source IP',
    destination_ip: 'Destination IP',
    os: 'OS',
    q: 'Query',
    created_at: 'Created',
    id: 'ID',
    incident_id: 'Incident ID',
    target_id: 'Record ID',
    event_ids: 'Event IDs',
    alert_ids: 'Alert IDs',
  }
  return t(en[k] || pretty(k), arabic[k] || en[k] || pretty(k))
}
