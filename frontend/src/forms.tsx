import { ImportError, sendLog, type Progress } from './importer'
import { localValue } from './learn'
import { useState, type FormEvent } from 'react'
import { Check, LoaderCircle, Upload } from 'lucide-react'
import { fmt, query, request, severities, severityName, useT, type Row } from './lib'
import { Dialog, label } from './shared'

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
  ],
  severity: ['medium', 'informational', 'low', 'high', 'critical'],
  criticality: ['medium', 'low', 'high', 'critical'],
  kind: ['sigma', 'yara'],
  role: [...roles].reverse(),
  resource: resources,
  expected: ['false', 'true'],
  enabled: ['true', 'false'],
}
export function formData(f: HTMLFormElement) {
  const obj: Record<string, unknown> = {}
  for (const [k, v] of new FormData(f)) {
    if (typeof v !== 'string' || v === '') continue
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
}: {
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
  const stages: Record<string, string> = {
    upload: t('Uploading', 'رفع الملف'),
    queued: t('Queued', 'في الانتظار'),
    parsing: t('Parsing', 'قراءة السجلات'),
    normalizing: t('Normalizing', 'توحيد الحقول'),
    storing: t('Saving', 'حفظ البيانات'),
    detecting: t('Detecting', 'فحص القواعد'),
    completed: t('Complete', 'اكتمل'),
    failed: t('Failed', 'فشل'),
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
    const f = e.currentTarget,
      preview = (e.nativeEvent as SubmitEvent).submitter?.getAttribute('value') === 'preview'
    try {
      const data = formData(f),
        body = new FormData()
      if (upload) {
        const file = new FormData(f).get('file') as File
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
                      ? (k === 'events' ? 'ingest' : k) +
                        '?' +
                        query(data as Record<string, string>)
                      : k + (row ? '/' + encodeURIComponent(row.id) : '')
      if (row && k === 'indicators' && !('expires_at' in data) && row.expires_at)
        data.expires_at = null
      if (row && k === 'hunts')
        for (const field of [
          'q',
          'host',
          'event_type',
          'source',
          'severity',
          'hours',
          'since',
          'until',
        ])
          if (!(field in data) && row[field]) data[field] = field === 'hours' ? 0 : ''
      const out =
        k === 'events'
          ? await sendLog(path, body, update, retry)
          : await request(path, upload ? body : data, row && !custody ? 'PATCH' : 'POST')
      if (k === 'events' && out.status === 'failed') {
        again(Number(out.attempt_id))
        done()
        fail(String(out.error))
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
        if (e.attempt) again(e.attempt)
        done()
      }
      fail((e as Error).message)
    } finally {
      set(false)
    }
  }
  return (
    <Dialog title={a.title} close={close} busy={busy}>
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
            'Re-evaluate stored records with enabled detection rules?',
            'إعادة تقييم السجلات باستخدام القواعد المفعلة؟',
          )}
        </p>
      )}
      {k === 'seed' && (
        <p>
          {t(
            'Add synthetic training records to this database? Use a dedicated lab database.',
            'إضافة بيانات تدريب اصطناعية إلى هذه القاعدة؟ استخدم قاعدة مخصصة للمختبر.',
          )}
        </p>
      )}
      {upload && (
        <p>
          {t(
            'Only import files you are authorized to analyze.',
            'استورد ملفات مصرحاً لك بتحليلها فقط.',
          )}{' '}
          · {k === 'events' ? 10 : k === 'ioc' ? 1 : 8} MiB
        </p>
      )}
      {!saved && (
        <form onSubmit={submit} className="editor">
          {keys
            .split(' ')
            .filter(Boolean)
            .map((raw) => {
              const key = raw.replace('!', ''),
                required = raw.endsWith('!')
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
                    <textarea {...props} rows={key === 'definition' ? 10 : 3} />
                  ) : (
                    <input
                      {...props}
                      placeholder={
                        many
                          ? t('Comma-separated', 'بفواصل إنجليزية')
                          : key === 'q'
                            ? 'host:lab-01'
                            : password
                              ? '12–128'
                              : ''
                      }
                      min={numeric ? 0 : undefined}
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
          {busy &&
            (progress ? (
              <div className="wide progress" role="status">
                <strong>{stages[progress.stage] ?? progress.stage}</strong>
                <span>
                  {progress.total > 0 ? progress.processed + ' / ' + progress.total + ' · ' : ''}
                  {progress.percent}%
                </span>
                <progress max={100} value={progress.percent} aria-label={stages[progress.stage]} />
              </div>
            ) : (
              <progress className="wide" aria-label={t('Processing', 'قيد المعالجة')} />
            ))}
          <div className="wide actions">
            {k === 'rules' && !row && (
              <button disabled={busy} value="preview">
                {t('Preview', 'معاينة')}
              </button>
            )}
            <button className="primary" disabled={busy}>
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
      {err && <p role="alert">{err}</p>}
      {result && (
        <>
          <h3>{saved ? t('Result', 'النتيجة') : t('Preview', 'معاينة')}</h3>
          {k === 'events' ? (
            <dl>
              {Object.entries(result).map(([k, v]) => (
                <div key={k}>
                  <dt>{label(t, k)}</dt>
                  <dd>{fmt(v)}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <pre>{JSON.stringify(result, null, 2)}</pre>
          )}
        </>
      )}
    </Dialog>
  )
}
