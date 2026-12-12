import { useState } from 'react'
import { Archive, BadgeCheck, Database, LockKeyhole } from 'lucide-react'
import { number, request, useData, useT, type Lang } from './lib'
import './assurance.css'

type Status = 'unsigned' | 'untrusted' | 'failed' | 'valid'
type Proof = { status: Status; reason?: string; key_id?: string; can_attach?: boolean }
function outcome(t: Lang, p: Proof) {
  if (p.reason === 'checkpoint_mismatch')
    return t('Failed · different custody checkpoint', 'فشل التحقق · نقطة الحيازة مختلفة')
  return {
    unsigned: t('Unsigned', 'غير موقّع'),
    valid: t('Valid · current trusted key', 'صحيح · مفتاح موثوق حاليًا'),
    failed: t(
      'Failed · check the file, signature and latest receipt',
      'فشل التحقق · راجع الملف والتوقيع وآخر إيصال',
    ),
    untrusted: t('Untrusted key', 'مفتاح غير موثوق'),
  }[p.status]
}
export function EvidenceAssurance({ id }: { id: string | number }) {
  const t = useT(),
    [revision, refresh] = useState(0),
    [busy, setBusy] = useState(false),
    [notice, setNotice] = useState<'size' | 'offline' | Proof>()
  const path = 'evidence/' + id + '/signature'
  const { data, error } = useData<Proof>(path, revision)
  async function attach(file: File) {
    if (file.size > 4 * 1024 * 1024 || !file.name.toLowerCase().endsWith('.json')) {
      setNotice('size')
      return
    }
    setBusy(true)
    setNotice(undefined)
    try {
      const form = new FormData()
      form.append('file', file)
      const result = await request<Proof>(path, form)
      setNotice(result)
      if (result.status === 'valid') refresh((v) => v + 1)
    } catch {
      setNotice('offline')
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="brief assurance">
      <h3>
        <BadgeCheck />
        {t('Custody signature', 'توقيع الحيازة')} · Ed25519
      </h3>
      <p role="status">
        {data
          ? outcome(t, data)
          : error
            ? t('Cannot read signature', 'تعذّر قراءة التوقيع')
            : t('Checking…', 'جارٍ التحقق…')}
      </p>
      {data?.key_id && <code dir="ltr">{data.key_id}</code>}
      <p>
        {t(
          'A new custody entry needs a fresh signature. Verify against an independently trusted public key.',
          'تحتاج كل إضافة لسجل الحيازة إلى توقيع جديد. تحقّق بمفتاح عام موثوق من مصدر مستقل.',
        )}
      </p>
      {data?.can_attach && (
        <label>
          {t(
            'Attach signed JSON only · never upload private keys',
            'أرفق حزمة JSON الموقعة فقط · لا ترفع المفتاح الخاص',
          )}
          <input
            type="file"
            accept=".json"
            disabled={busy}
            onChange={(e) => {
              const file = e.currentTarget.files?.[0]
              e.currentTarget.value = ''
              if (file) void attach(file)
            }}
          />
        </label>
      )}
      <p role="status">
        {busy
          ? t('Verifying…', 'جارٍ التحقق…')
          : notice === 'size'
            ? t('Choose signed JSON up to 4 MiB', 'اختر ملف JSON موقّعًا بحجم يصل إلى ٤ ميبيبايت')
            : notice === 'offline'
              ? t(
                  'Unable to confirm. Refresh and check your access.',
                  'تعذّر تأكيد النتيجة. حدّث الصفحة وراجع صلاحيتك.',
                )
              : notice
                ? t('Submitted packet · ', 'الحزمة المرسلة · ') + outcome(t, notice)
                : ''}
      </p>
    </section>
  )
}

type Entry = {
  id: number
  name: string
  bytes: number
  created: string
  revision: string
  eligible: boolean
  hold: boolean
  cases: number[]
  reports: number[]
  reasons: string[]
}
type Preview = {
  items: Entry[]
  scope: string
  total: number
  offset: number
  days: number
  automatic: false
  idle: boolean
  preview: string
  storage: Record<string, number>
}
type Receipt = { removed: number; backup: string; manifest_sha256: string }
const sizes = (n: number) =>
  n < 1024
    ? number(n) + ' B'
    : n < 1024 ** 2
      ? number(n / 1024) + ' KiB'
      : number(n / 1024 ** 2) + ' MiB'
export function Retention() {
  const t = useT(),
    [view, show] = useState<Preview>(),
    [selected, select] = useState<number[]>([]),
    [busy, setBusy] = useState(false),
    [phrase, setPhrase] = useState(''),
    [message, setNotice] = useState<'hold' | 'ready' | 'removed' | ''>(''),
    [issue, fail] = useState<'preview' | 'execute' | ''>(''),
    [receipt, save] = useState<Receipt>()
  const notice =
    message === 'ready'
      ? t('Preview ready', 'المعاينة جاهزة')
      : message === 'hold'
        ? t('Hold updated. Preview refreshed.', 'حُدّث الحجز والمعاينة.')
        : message === 'removed'
          ? t(
              'Removal recorded. Keep the recovery snapshot.',
              'سُجّلت الإزالة. احتفظ بنسخة الاستعادة.',
            )
          : ''
  const error =
    issue === 'preview'
      ? t(
          'Could not refresh. Check administrator access and storage.',
          'تعذّر التحديث. راجع صلاحية الإدارة والتخزين.',
        )
      : issue === 'execute'
        ? t(
            'No confirmation. Check the audit log, pending imports and backup space before a new preview.',
            'لا يوجد تأكيد. افحص سجل التدقيق والاستيراد المعلّق ومساحة النسخ قبل معاينة جديدة.',
          )
        : ''
  const names: Record<string, string> = {
    unknown: t('Missing digest', 'البصمة مفقودة'),
    expired: t('Past retention period', 'انتهت مدة الاحتفاظ'),
    held: t('On hold', 'محجوز'),
    recent: t('Within retention period', 'ضمن مدة الاحتفاظ'),
    evidence: t('Case evidence', 'دليل قضية'),
    report: t('In a report', 'مذكور في تقرير'),
  }
  async function preview(scope: string, offset = 0, row?: Entry) {
    setBusy(true)
    select([])
    setPhrase('')
    fail('')
    setNotice('')
    show(undefined)
    try {
      if (row)
        await request('retention/' + scope + '/' + row.id + '/hold', {
          enabled: !row.hold,
          revision: row.revision,
        })
      const next = await request<Preview>(
        'retention/preview?scope=' + scope + '&offset=' + offset,
        {},
      )
      show(next)
      setNotice(row ? 'hold' : 'ready')
    } catch {
      fail('preview')
    } finally {
      setBusy(false)
    }
  }
  async function execute(p: Preview) {
    setBusy(true)
    fail('')
    setNotice('')
    save(undefined)
    try {
      save(
        await request<Receipt>('retention/execute', {
          ids: selected,
          preview: p.preview,
          confirm: phrase,
        }),
      )
      setNotice('removed')
    } catch {
      fail('execute')
    } finally {
      setBusy(false)
      select([])
      setPhrase('')
      show(undefined)
    }
  }
  return (
    <section className="assurance retention">
      <h3>
        <Archive />
        {t('Manual retention', 'الاحتفاظ اليدوي')}
      </h3>
      <p>
        {t(
          'Automatic removal is off. Only expired analysis rows can be removed. Evidence, imports, audit records, holds and report references stay protected.',
          'الإزالة الآلية معطّلة. يمكن إزالة نتائج التحليل القديمة فقط. تبقى الأدلة والاستيرادات وسجل التدقيق والمحجوزات ومراجع التقارير محمية.',
        )}
      </p>
      <div className="assure-actions">
        <button type="button" disabled={busy} onClick={() => void preview('files')}>
          {t('Preview files', 'معاينة الملفات')}
        </button>
        <button type="button" disabled={busy} onClick={() => void preview('network')}>
          {t('Preview captures', 'معاينة نتائج الشبكة')}
        </button>
      </div>
      <p role="status">{busy ? t('Working…', 'جارٍ التنفيذ…') : notice}</p>
      {error && <p role="alert">{error}</p>}
      {receipt && (
        <div className="brief" role="status">
          {t('Last removal', 'آخر إزالة')} · {receipt.removed}
          <code dir="ltr">retention-backups/{receipt.backup}</code>
          <code dir="ltr">SHA-256 {receipt.manifest_sha256}</code>
        </div>
      )}
      {view && (
        <>
          <h3>
            <Database />
            {t('Local storage', 'التخزين المحلي')} · {view.days} {t('days', 'يومًا')}
          </h3>
          <dl className="assure-metrics">
            {Object.entries({
              vault: t('Vault', 'الأدلة'),
              database: t('Local database', 'القاعدة المحلية'),
              queue: t('Queue', 'الطابور'),
              queue_limit: t('Queue limit', 'حد الطابور'),
              input_limit: t('Per import', 'لكل استيراد'),
              backups: t('Recovery copies', 'نسخ الاستعادة'),
              other: t('Other', 'أخرى'),
              free: t('Free', 'المتاح'),
            }).map(([key, title]) => (
              <div key={key}>
                <dt>{title}</dt>
                <dd dir="ltr">{sizes(view.storage[key])}</dd>
              </div>
            ))}
          </dl>
          {!view.idle && (
            <p role="alert">
              {t('Finish pending imports before removal.', 'أكمل الاستيرادات المعلقة قبل الإزالة.')}
            </p>
          )}
          <p>
            {view.scope === 'files'
              ? t('File analyses', 'تحليلات الملفات')
              : t('Capture analyses', 'تحليلات الشبكة')}{' '}
            · {number(view.total)} ·{' '}
            {t(
              'Estimated JSON size. Local storage excludes external databases.',
              'حجم JSON تقديري. القياس المحلي لا يشمل قواعد البيانات الخارجية.',
            )}
          </p>
          {!view.items.length && <p>{t('No analyses here yet.', 'لا توجد تحليلات هنا بعد.')}</p>}
          {view.items.map((row) => (
            <div className="assure-item" key={row.id}>
              <div>
                <label>
                  <input
                    type="checkbox"
                    disabled={!row.eligible || busy || !view.idle}
                    checked={selected.includes(row.id)}
                    onChange={(e) => {
                      select(
                        e.currentTarget.checked
                          ? [...selected, row.id]
                          : selected.filter((id) => id !== row.id),
                      )
                      setPhrase('')
                    }}
                  />
                  <bdi>
                    #{row.id} · {row.name}
                  </bdi>
                </label>
                <small>
                  <bdi>
                    {row.created.slice(0, 10)} · {sizes(row.bytes)}
                  </bdi>{' '}
                  · {row.reasons.map((k) => names[k]).join(' · ')}
                </small>
                <p>
                  {t('Cases', 'القضايا')} {row.cases.join(', ') || '—'} · {t('Reports', 'التقارير')}{' '}
                  {row.reports.join(', ') || '—'}
                </p>
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => void preview(view.scope, view.offset, row)}
              >
                <LockKeyhole />
                {row.hold ? t('Release hold', 'رفع الحجز') : t('Place hold', 'وضع حجز')}
              </button>
            </div>
          ))}
          <div className="assure-actions">
            {view.offset > 0 && (
              <button type="button" onClick={() => void preview(view.scope, view.offset - 100)}>
                {t('Previous', 'السابق')}
              </button>
            )}
            {view.offset + view.items.length < view.total && (
              <button type="button" onClick={() => void preview(view.scope, view.offset + 100)}>
                {t('Next', 'التالي')}
              </button>
            )}
          </div>
          {selected.length > 0 && (
            <div className="brief">
              <label>
                {t(
                  'A recovery snapshot is required and will be created. Type REMOVE to confirm.',
                  'ستُنشأ نسخة استعادة إلزامية. اكتب REMOVE لتأكيد الإزالة.',
                )}
                <input
                  dir="ltr"
                  value={phrase}
                  onChange={(e) => setPhrase(e.target.value)}
                  autoComplete="off"
                />
              </label>
              <button
                type="button"
                disabled={busy || !view.idle || phrase !== 'REMOVE'}
                onClick={() => void execute(view)}
              >
                {t('Back up and remove selected', 'نسخ احتياطي وإزالة المحدّد')} ({selected.length})
              </button>
            </div>
          )}
        </>
      )}
    </section>
  )
}
