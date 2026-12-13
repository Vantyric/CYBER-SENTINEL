import { importMessage, importValue } from './importMessages'
import {
  cancelImport,
  importFinished,
  ImportError,
  sendLog,
  watchImport,
  type Progress,
} from './importer'
import { localValue } from './learn'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Check, LoaderCircle, Upload } from 'lucide-react'
import { query, request, severities, severityName, useT, type Row } from './lib'
import { Dialog, label } from './shared'
import { Replay } from './records'

export const states: Record<string, string[]> = {
  alerts: ['New', 'Acknowledged', 'Investigating', 'Escalated', 'Resolved', 'False Positive'],
  incidents: [
    'New',
    'Triage',
    'Investigation',
    'Containment Planning',
    'Remediation Planning',
    'Recovery',
    'Closed',
  ],
  batch: ['Acknowledged', 'Investigating', 'Escalated', 'Resolved', 'False Positive'],
  reviews: ['New', 'Reviewed', 'Resolved'],
  indicators: ['active', 'inactive'],
}
export const roles = [
  'Administrator',
  'SOC Analyst',
  'Incident Responder',
  'Digital Forensics Analyst',
  'Threat Intelligence Analyst',
  'Viewer',
]
export const resources = [
  'overview',
  'incidents',
  'alerts',
  'events',
  'network',
  'evidence',
  'indicators',
  'files',
  'rules',
  'hunts',
  'reviews',
]
const inputs: Record<string, string> = {
  promote: 'title! event_ids!',
  batch: 'ids! status!',
  reviews: 'source! firewall updates ssh_root mfa public_write services_reviewed',
  rescan: '',
  ioc: 'file!',
  events: 'file! format!',
  alerts: 'status owner severity reason incident_id note',
  incidents: 'title! description severity owner status alert_ids event_ids tasks actions lessons',
  assets: 'host! os address environment owner criticality type expected sources',
  indicators: 'type! value! source! confidence severity tags status expires_at notes',
  hunts: 'title! q host source event_type severity hours since until notes outcome',
  rules: 'kind! definition! source! license!',
  users: 'username! password! role!',
  password: 'current! password!',
  network: 'file!',
  files: 'file!',
  evidence: 'file! incident_id! source!',
  reports: 'title! resource! target_id',
  transfer: 'owner!',
  seed: '',
  verify: '',
}
const options: Record<string, string[]> = {
  firewall: ['', 'enabled', 'disabled'],
  updates: ['', 'current', 'pending'],
  ssh_root: ['', 'enabled', 'disabled'],
  mfa: ['', 'enabled', 'disabled'],
  public_write: ['', 'enabled', 'disabled'],
  services_reviewed: ['', 'yes', 'no'],
  format: [
    'auto',
    'json',
    'jsonl',
    'csv',
    'syslog',
    'linux',
    'ssh',
    'apache',
    'nginx',
    'windows',
    'evtx',
    'firewall',
    'zeek',
    'suricata',
    'wazuh',
    'osquery',
  ],
  severity: ['medium', 'informational', 'low', 'high', 'critical'],
  criticality: ['medium', 'low', 'high', 'critical'],
  kind: ['sigma', 'yara'],
  role: [...roles].reverse(),
  resource: resources,
  expected: ['false', 'true'],
  enabled: ['true', 'false'],
}
// PATCH omits unchanged blanks. A field that had a value and was erased needs
// an explicit reset. Case links and appended notes are never replaced this way.
const clearable: Record<string, string[]> = {
  alerts: ['owner'],
  incidents: ['description', 'owner', 'tasks', 'actions', 'lessons'],
  assets: ['os', 'address', 'environment', 'owner', 'type', 'sources'],
  indicators: ['tags', 'expires_at', 'notes'],
  hunts: [
    'q',
    'host',
    'event_type',
    'source',
    'severity',
    'hours',
    'since',
    'until',
    'notes',
    'outcome',
  ],
}
export function formData(form: FormData, resource: string, row?: Row) {
  const obj: Record<string, unknown> = {}
  for (const [k, v] of form) {
    if (typeof v !== 'string') continue
    if (v === '') {
      const old = row?.[k]
      if (!old || !clearable[resource]?.includes(k)) continue
      if (Array.isArray(old)) {
        if (old.length) obj[k] = []
      } else obj[k] = k === 'expires_at' ? null : k === 'hours' ? 0 : ''
      continue
    }
    if (['ids', 'alert_ids', 'event_ids', 'tags', 'sources', 'tasks'].includes(k)) {
      const arr = v
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
      obj[k] = k === 'ids' || k.endsWith('_ids') ? arr.map(Number) : arr
    } else if (['confidence', 'hours', 'incident_id'].includes(k)) obj[k] = Number(v)
    else if (k === 'target_id') obj[k] = /^\d+$/.test(v) ? Number(v) : v
    else if (['expected', 'enabled'].includes(k)) obj[k] = v === 'true'
    else if (k === 'expires_at') obj[k] = new Date(v).toISOString()
    else obj[k] = v
  }
  return obj
}
export type Action = { title: string; key: string; row?: Row; defaults?: Record<string, unknown> }
export function Editor({
  action: a,
  close,
  done,
  history,
}: {
  history: () => void
  action: Action
  close: () => void
  done: () => void
}) {
  const { key: k, row } = a
  const [busy, set] = useState(false),
    [err, fail] = useState(''),
    [result, show] = useState<Row>(),
    [saved, mark] = useState(false)
  const t = useT()
  const [progress, update] = useState<Progress>()
  const [retry, again] = useState<number | undefined>(a.defaults?.retry_of as number | undefined)
  const followId = Number(a.defaults?.follow_id) || undefined
  const [jobId, track] = useState<number | undefined>(followId)
  const [trackingOnly, followOnly] = useState(Boolean(followId))
  const [pendingJob, pending] = useState(Boolean(followId))
  const [cancelling, cancellingNow] = useState(false)
  const controller = useRef<AbortController | null>(null)
  const confirmed = useRef(new Set<number>())
  const stages: Record<string, string> = {
    upload: t('Uploading', 'رفع الملف'),
    confirming: t('Waiting for server acceptance', 'بانتظار تأكيد استلام الخادم'),
    checking: t('Checking saved status', 'التحقق من الحالة المحفوظة'),
    queued: t('Queued', 'في الانتظار'),
    running: t('Processing', 'قيد المعالجة'),
    parsing: t('Parsing', 'قراءة السجلات'),
    normalizing: t('Normalizing', 'توحيد الحقول'),
    storing: t('Saving', 'حفظ البيانات'),
    detecting: t('Detecting', 'فحص القواعد'),
    completed: t('Complete', 'اكتمل'),
    partial: t('Completed with rejected records', 'اكتمل مع سجلات مرفوضة'),
    failed: t('Failed', 'فشل'),
    cancelling: t('Cancellation requested', 'طُلب الإلغاء'),
    cancelled: t('Cancelled', 'أُلغي'),
  }

  function importFailure(error: Error) {
    if (!(error instanceof ImportError)) return importMessage(t, error.message)
    if (error.kind === 'connection')
      return t(
        'Acceptance is uncertain. Check Settings → Import history before sending the file again.',
        'لم يتأكد قبول الملف. راجع الإعدادات ← سجل الاستيراد قبل إرساله مجددًا.',
      )
    if (error.kind === 'aborted')
      return t(
        'Sending stopped. This does not confirm cancellation on the server. Check import history before retrying.',
        'توقف الإرسال. هذا لا يؤكد إلغاء المهمة على الخادم. راجع سجل الاستيراد قبل إعادة المحاولة.',
      )
    if (error.kind === 'expired')
      return t(
        'Your session expired. Sign in to check the import.',
        'انتهت جلستك. سجّل الدخول لمتابعة الاستيراد.',
      )
    if (error.kind === 'unavailable')
      return t(
        'This import is unavailable to your current account. Check import history; its result has not been confirmed.',
        'هذه المهمة غير متاحة لحسابك الحالي. راجع سجل الاستيراد؛ لم تُؤكد نتيجتها.',
      )
    return importMessage(t, error.message)
  }

  function finishImport(out: Row) {
    confirmed.current.add(Number(out.attempt_id ?? out.id))
    pending(false)
    fail('')
    show(out)
    done()
    if (['failed', 'cancelled'].includes(String(out.status))) {
      again(Number(out.attempt_id ?? out.id))
      followOnly(false)
      mark(false)
      if (out.status === 'failed')
        fail(
          t(
            'Import failed. Check the details and file format before retrying.',
            'فشل الاستيراد. راجع التفاصيل وصيغة الملف قبل إعادة المحاولة.',
          ),
        )
    } else mark(true)
  }

  function followJob(id: number) {
    controller.current?.abort()
    const active = new AbortController()
    controller.current = active
    track(id)
    set(true)
    pending(true)
    fail('')
    void watchImport(id, update, active.signal)
      .then((out) => {
        if (!active.signal.aborted) finishImport(out)
      })
      .catch((error: Error) => {
        if (!active.signal.aborted) fail(importFailure(error))
      })
      .finally(() => {
        if (!active.signal.aborted) set(false)
      })
  }

  useEffect(() => {
    if (k === 'events' && followId) followJob(followId)
    return () => controller.current?.abort()
    // This dialog owns one import. Parent refreshes must not restart the monitor.
  }, [followId, k])

  async function cancelJob() {
    if (!jobId) return
    cancellingNow(true)
    fail('')
    try {
      const current = await cancelImport(jobId)
      if (confirmed.current.has(jobId)) return
      update({ ...current, connection: 'online' })
      if (importFinished(current.status)) finishImport(current)
    } catch (error) {
      if (confirmed.current.has(jobId)) return
      fail(
        error instanceof ImportError && error.kind === 'conflict'
          ? t(
              'The import has already finished. Checking its final result…',
              'انتهت المهمة بالفعل. جارٍ التحقق من النتيجة النهائية…',
            )
          : t(
              'Cancellation was not confirmed. The import may still be running.',
              'لم يُؤكد الإلغاء. قد تكون المهمة ما زالت قيد التنفيذ.',
            ),
      )
    } finally {
      cancellingNow(false)
    }
  }

  const keys =
    row && k === 'incidents'
      ? inputs[k] + ' note decision'
      : row && k === 'reviews'
        ? 'status'
        : row && k === 'rules'
          ? 'enabled'
          : row && k === 'users'
            ? 'role enabled'
            : inputs[k]
  const upload = keys.includes('file!')
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    fail('')
    set(true)
    show(undefined)
    if (k === 'events') {
      update(undefined)
      track(undefined)
      controller.current = new AbortController()
    }
    const f = e.currentTarget,
      preview = (e.nativeEvent as SubmitEvent).submitter?.getAttribute('value') === 'preview'
    try {
      const form = new FormData(f),
        data = formData(form, k, row),
        body = new FormData()
      if (upload) {
        const file = form.get('file') as File
        if (!file.size || file.size > (k === 'events' ? 10 : k === 'ioc' ? 1 : 8) * 1024 ** 2)
          throw new Error(t('Check file size and limits.', 'تحقق من حجم الملف والحد المسموح.'))
        body.set('file', file)
      }
      const custody = ['transfer', 'verify'].includes(k)
      const path =
        k === 'promote'
          ? 'hunts/' + a.defaults?.hunt + '/promote'
          : k === 'batch'
            ? 'alerts/batch'
            : k === 'ioc'
              ? 'indicators/import'
              : k === 'seed'
                ? 'lab/seed'
                : custody
                  ? 'evidence/' + row?.id + '/' + k
                  : preview
                    ? 'rules/preview'
                    : upload
                      ? (k === 'events' ? 'ingest/jobs' : k) +
                        '?' +
                        query(data as Record<string, string>)
                      : k + (row ? '/' + encodeURIComponent(row.id) : '')
      const out =
        k === 'events'
          ? await sendLog(path, body, update, retry, {
              signal: controller.current!.signal,
              registered: (job) => {
                track(job.attempt_id)
                pending(true)
                done()
              },
            })
          : await request(path, upload ? body : data, row && !custody ? 'PATCH' : 'POST')
      if (k === 'events') {
        finishImport(out)
        return
      }
      if (!preview) {
        done()
        mark(true)
      }
      if (preview || ['verify', 'events', 'seed', 'ioc', 'rescan', 'batch'].includes(k)) show(out)
      else close()
    } catch (e) {
      if (e instanceof ImportError) {
        if (e.attempt && e.kind === 'response') again(e.attempt)
        done()
      }
      fail(k === 'events' ? importFailure(e as Error) : importMessage(t, (e as Error).message))
    } finally {
      set(false)
    }
  }
  return (
    <Dialog title={a.title} close={close} busy={busy && !(k === 'events' && jobId)}>
      {k === 'promote' && (
        <p>
          {t(
            'Only reviewed IDs matching the saved hunt can enter this case.',
            'اختر فقط أرقام الأحداث التي راجعتها وتطابق البحث المحفوظ.',
          )}
        </p>
      )}
      {k === 'events' && retry && !saved && (
        <p>
          {t('Retry attempt', 'أعد محاولة الاستيراد')} #{retry} ·{' '}
          {t(
            'Use the same file and select the corrected format.',
            'استخدم الملف ذاته واختر الصيغة الصحيحة.',
          )}
        </p>
      )}
      {k === 'incidents' && (
        <p>
          {t(
            'The owner is an assignment label. Open the saved case to manage member access. Links add records to the case.',
            'المسؤول تسمية للتكليف. تُدار صلاحيات الأعضاء من الحادثة بعد حفظها. تضيف الروابط سجلات إلى الحادثة.',
          )}
        </p>
      )}
      {k === 'alerts' && (
        <p>
          {t(
            'A severity change requires a reason. Linking needs permission to edit the destination case.',
            'يتطلب تغيير الخطورة سبباً. يتطلب الربط صلاحية تعديل الحادثة المقصودة.',
          )}
        </p>
      )}
      {k === 'network' && (
        <p>{t(
          'Authorized captures up to 8 MiB. PCAP 2.4 or PCAPNG 1.0 enhanced packets, Ethernet or raw IP.',
          'لقطات مصرّح بها حتى 8 MiB. يدعم PCAP 2.4 وحزم PCAPNG 1.0 المحسّنة من نوع Ethernet أو IP الخام.',
        )}</p>
      )}
      {k === 'evidence' && (
        <p>
          {t(
            'Choose a case where you can manage evidence. A second case requires a separate intake.',
            'اختر حادثة تملك فيها إدارة الأدلة. تحتاج الحادثة الثانية إلى استلام منفصل.',
          )}
        </p>
      )}
      {k === 'rules' && !row && (
        <p>
          {t(
            'Only the supported Sigma and YARA subsets are accepted. Check the source and license before saving.',
            'تُقبل الصيغ المدعومة فقط من Sigma وYARA. تحقق من المصدر والترخيص قبل الحفظ.',
          )}
        </p>
      )}
      {k === 'batch' && (
        <p>
          {t(
            'Review the alert IDs carefully. This status change applies to every listed alert.',
            'راجع أرقام التنبيهات. سيُطبّق التغيير على كل التنبيهات المحددة.',
          )}
        </p>
      )}
      {k === 'rescan' && (
        <p>
          {t(
            'Re-evaluate recent events with enabled rules? The default is 25,000 events, configurable up to 50,000. This may add alerts and supporting evidence. Up to 200 expected hosts are checked separately.',
            'إعادة تقييم الأحداث الأخيرة بالقواعد المفعّلة؟ الحد الافتراضي 25,000 حدث ويمكن ضبطه حتى 50,000. قد تضاف تنبيهات وأدلة داعمة ويُفحص حتى 200 جهاز متوقع الإرسال بشكل منفصل.',
          )}
        </p>
      )}
      {k === 'seed' && (
        <p>
          {t(
            'Load 30 exercises in an empty lab or update the ten existing RC3 cards? Use only an isolated training workspace.',
            'تحميل 30 تمريناً في مختبر فارغ أو تحديث بطاقات RC3 العشر؟ استخدم مساحة تدريب معزولة فقط.',
          )}
        </p>
      )}
      {upload && !trackingOnly && (
        <p>
          {t(
            'Only import files you are authorized to analyze.',
            'استورد ملفات مصرحاً لك بتحليلها فقط.',
          )}{' '}
          · {k === 'events' ? 10 : k === 'ioc' ? 1 : 8} MiB
        </p>
      )}
      {!saved && !trackingOnly && (
        <form onSubmit={submit} className="editor">
          {keys
            .split(' ')
            .filter(Boolean)
            .map((raw) => {
              const key = raw.replace('!', ''),
                required = raw.endsWith('!') || (!!row && key === 'confidence')
              const list =
                k === 'hunts' && key === 'severity'
                  ? ['', ...severities]
                  : key === 'status'
                    ? states[k]
                    : key === 'type' && k === 'indicators'
                      ? ['ip', 'domain', 'url', 'hash']
                      : options[key]
              const value = a.defaults?.[key] ?? (row && key !== 'reason' ? row[key] : undefined)
              const initial =
                key === 'expires_at' && value
                  ? new Date(
                      +new Date(String(value)) -
                        new Date(String(value)).getTimezoneOffset() * 60000,
                    )
                      .toISOString()
                      .slice(0, 16)
                  : value == null
                    ? ''
                    : Array.isArray(value)
                      ? value.join(', ')
                      : String(value)
              const props = { name: key, required, defaultValue: initial, disabled: busy }
              const numeric = ['incident_id', 'confidence', 'hours'].includes(key)
              const multi = [
                'notes',
                'note',
                'description',
                'definition',
                'lessons',
                'decision',
              ].includes(key)
              const many = ['ids', 'alert_ids', 'event_ids', 'tags', 'tasks', 'sources'].includes(
                key,
              )
              const password = ['password', 'current'].includes(key)
              return (
                <label key={key} className={multi || key === 'file' ? 'wide' : ''}>
                  {key === 'file' ? t('File', 'الملف') : label(t, key)}
                  {required ? ' *' : ''}
                  {key === 'file' ? (
                    <input
                      type="file"
                      required
                      name="file"
                      disabled={busy}
                      onChange={() => {
                        if (!a.defaults?.retry_of) again(undefined)
                      }}
                    />
                  ) : list ? (
                    <select {...props}>
                      {list.map((o) => (
                        <option key={o} value={o}>
                          {severities.includes(o) ? severityName(t, o) : localValue(t, key, o)}
                        </option>
                      ))}
                    </select>
                  ) : multi ? (
                    <textarea
                      dir={key === 'definition' ? 'ltr' : 'auto'}
                      {...props}
                      rows={key === 'definition' ? 10 : 3}
                    />
                  ) : (
                    <input
                      {...props}
                      dir={
                        numeric ||
                        password ||
                        ['address', 'url', 'username', 'host', 'since', 'until'].includes(key)
                          ? 'ltr'
                          : 'auto'
                      }
                      placeholder={
                        many
                          ? t('Comma-separated', 'بفواصل إنجليزية')
                          : key === 'q'
                            ? 'host:lab-01'
                            : password
                              ? '12–128'
                              : ''
                      }
                      minLength={key === 'password' ? 12 : undefined}
                      maxLength={key === 'password' ? 128 : key === 'q' ? 400 : undefined}
                      min={numeric ? (key === 'incident_id' ? 1 : 0) : undefined}
                      max={key === 'confidence' ? 100 : undefined}
                      type={
                        password
                          ? 'password'
                          : numeric
                            ? 'number'
                            : key === 'expires_at'
                              ? 'datetime-local'
                              : 'text'
                      }
                      autoComplete={
                        password ? (key === 'current' ? 'current-password' : 'new-password') : 'off'
                      }
                    />
                  )}
                </label>
              )
            })}
          <div className="wide actions">
            {k === 'rules' && !row && (
              <button disabled={busy} value="preview">
                {t('Preview', 'معاينة')}
              </button>
            )}
            <button className="primary" disabled={busy || pendingJob}>
              {busy ? <LoaderCircle className="spin" /> : upload ? <Upload /> : <Check />}
              {upload
                ? retry
                  ? t('Retry import', 'إعادة المحاولة')
                  : t('Import', 'استيراد')
                : t('Confirm', 'تأكيد')}
            </button>
          </div>
        </form>
      )}
      {busy &&
        (progress ? (
          <div className="progress" role="status" aria-live="polite">
            <strong>{stages[progress.stage] ?? progress.stage}</strong>
            <span>
              {progress.stage === 'upload'
                ? progress.percent + '% ' + t('of file sent', 'من الملف أُرسل')
                : progress.total > 0
                  ? progress.processed +
                    ' / ' +
                    progress.total +
                    ' · ' +
                    t('records in this stage', 'سجل في هذه المرحلة')
                  : ['checking', 'confirming'].includes(progress.stage)
                    ? t('Waiting for a server response', 'بانتظار رد الخادم')
                    : t('Server processing', 'معالجة على الخادم')}
            </span>
            <progress
              max={100}
              value={progress.stage === 'upload' ? progress.percent : undefined}
              aria-label={stages[progress.stage] ?? t('Processing', 'قيد المعالجة')}
            />
          </div>
        ) : (
          <progress aria-label={t('Processing', 'قيد المعالجة')} />
        ))}
      {k === 'events' && progress?.connection === 'lost' && busy && (
        <p role="alert">
          {t(
            'Connection lost. This is the last known state, not a confirmed failure. Reconnecting… The server may still be working.',
            'انقطع الاتصال. هذه آخر حالة معروفة وليست تأكيدًا لفشل المهمة. جارٍ إعادة الاتصال… قد يستمر الخادم في المعالجة.',
          )}
        </p>
      )}
      {k === 'events' && jobId && (
        <p>
          {t('Import', 'الاستيراد')} #{jobId} ·{' '}
          {t(
            'Follow this import in Settings → Import history, including after reloading the page.',
            'تابع هذه المهمة من الإعدادات ← سجل الاستيراد، حتى بعد إعادة تحميل الصفحة.',
          )}
        </p>
      )}
      {k === 'events' && busy && jobId && (
        <p>
          {t(
            'Processing continues until the server confirms a final status. Closing this window keeps the job running.',
            'تستمر المعالجة حتى يؤكد الخادم الحالة النهائية. تبقى المهمة قيد التشغيل عند إغلاق هذه النافذة.',
          )}
        </p>
      )}
      {k === 'events' && busy && (
        <div className="actions">
          {jobId ? (
            <>
              <button
                type="button"
                disabled={
                  cancelling || progress?.cancel_requested || progress?.stage === 'cancelling'
                }
                onClick={() => void cancelJob()}
              >
                {cancelling
                  ? t('Sending cancellation request…', 'جارٍ إرسال طلب الإلغاء…')
                  : progress?.cancel_requested || progress?.stage === 'cancelling'
                    ? t('Cancellation requested', 'طُلب الإلغاء')
                    : t('Cancel import', 'إلغاء الاستيراد')}
              </button>
              <button type="button" onClick={close}>
                {t('Continue in background', 'متابعة في الخلفية')}
              </button>
            </>
          ) : (
            <button type="button" onClick={() => controller.current?.abort()}>
              {t('Stop sending', 'إيقاف الإرسال')}
            </button>
          )}
        </div>
      )}
      {k === 'events' && pendingJob && !busy && jobId && (
        <button type="button" onClick={() => followJob(jobId)}>
          {t('Check import status', 'التحقق من حالة الاستيراد')}
        </button>
      )}
      {err && <p role="alert">{err}</p>}
      {k === 'events' && !busy && (err || jobId) && (
        <button type="button" onClick={history}>
          {t('Open import history', 'فتح سجل الاستيراد')}
        </button>
      )}
      {result && (
        <>
          <h3>{saved || k === 'events' ? t('Result', 'النتيجة') : t('Preview', 'معاينة')}</h3>
          {k === 'events' && result.status === 'completed' && (
            <p role="status" aria-atomic="true">
              {t('Import complete.', 'اكتمل الاستيراد.')}
            </p>
          )}
          {k === 'events' && result.status === 'partial' && (
            <p role="status">
              {t(
                'Some records were rejected. Review the errors before retrying the same file.',
                'رُفضت بعض السجلات. راجع الأخطاء قبل إعادة محاولة الملف نفسه.',
              )}
            </p>
          )}
          {k === 'events' && result.status === 'cancelled' && (
            <p role="status">
              {t(
                'Import cancelled. No records from this attempt were committed.',
                'أُلغي الاستيراد. لم تُحفظ سجلات هذه المحاولة.',
              )}
            </p>
          )}
          <Replay row={result} />
          {k === 'events' ? (
            <dl>
              {Object.entries(result)
                .filter(([key]) =>
                  [
                    'attempt_id',
                    'status',
                    'accepted',
                    'rejected',
                    'duplicates',
                    'alerts',
                    'elapsed_ms',
                    'error',
                    'errors',
                  ].includes(key),
                )
                .map(([k, v]) => (
                  <div key={k}>
                    <dt>{label(t, k)}</dt>
                    <dd>
                      <bdi>{importValue(t, k, v)}</bdi>
                    </dd>
                  </div>
                ))}
            </dl>
          ) : (
            <>
              <p role="status">
                {k === 'verify'
                  ? result.valid
                    ? t('Digest and custody verified', 'نجح فحص البصمة وسجل الحيازة')
                    : t('Integrity check failed', 'فشل التحقق من السلامة')
                  : Object.entries(result)
                      .filter(([key]) =>
                        [
                          'accepted',
                          'rejected',
                          'duplicates',
                          'alerts',
                          'scenarios',
                          'updated',
                          'synthetic_matches',
                        ].includes(key),
                      )
                      .map(([key, value]) => label(t, key) + ' ' + String(value))
                      .join(' · ') || t('Saved', 'حُفظت النتيجة')}
              </p>
              <details>
                <summary>JSON</summary>
                <pre dir="ltr">{JSON.stringify(result, null, 2)}</pre>
              </details>
            </>
          )}
          {k === 'events' && result.status === 'partial' && saved && (
            <button
              type="button"
              onClick={() => {
                again(Number(result.attempt_id ?? result.id))
                followOnly(false)
                mark(false)
              }}
            >
              {t('Retry rejected import', 'إعادة محاولة الاستيراد الجزئي')}
            </button>
          )}
        </>
      )}
    </Dialog>
  )
}
