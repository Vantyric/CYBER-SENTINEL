import { useState } from 'react'
import { BookOpen, CheckCircle2, Fingerprint, ListChecks, ShieldCheck } from 'lucide-react'
import { fmt, number, request, useT, type Row } from './lib'
import { label } from './shared'
import { localValue } from './learn'

const facets: Record<string, string> = {
  events: 'source_type',
  alerts: 'severity',
  incidents: 'status',
  hunts: 'event_type',
  assets: 'environment',
  rules: 'kind',
  network: 'duration',
  files: 'type',
  evidence: 'source',
  indicators: 'type',
  reports: 'resource',
  attempts: 'status',
  reviews: 'status',
  users: 'role',
  audit: 'action',
  imports: 'format',
}
export function distribution(rows: Row[], field: string) {
  const groups = new Map<string, number>()
  rows.forEach((r) => {
    const key = fmt(r[field])
    groups.set(key, (groups.get(key) ?? 0) + 1)
  })
  return [...groups].sort((a, b) => b[1] - a[1]).slice(0, 4)
}
export function Breakdown({ k, items, total }: { k: string; items: Row[]; total: number }) {
  const t = useT(),
    field = facets[k]
  if (!items.length) return null
  if (k === 'lab')
    return (
      <div className="lab-intro">
        <BookOpen />
        <div>
          <strong>
            {number(total)} {t('guided exercises', 'تمارين موجهة')}
          </strong>
          <p>
            {t(
              'Review the linked observations, then compare your findings with the reference answer.',
              'راجع المشاهدات المرتبطة، ثم قارن نتائجك بالإجابة المرجعية.',
            )}
          </p>
        </div>
      </div>
    )
  if (!field) return null
  return (
    <div className="breakdown">
      <span>
        <strong>{number(total)}</strong>{' '}
        {total === 1 ? t('result', 'نتيجة') : t('results', 'نتائج')}
      </span>
      {items.length > 1 && (
        <>
          <span>
            {t('This page', 'الصفحة الحالية')} · {label(t, field)}
          </span>
          {distribution(items, field).map(([name, count], index) => (
            <span className="group" key={name}>
              <i
                style={{
                  background: ['var(--accent)', 'var(--blue)', 'var(--violet)', 'var(--muted)'][
                    index
                  ],
                }}
              />
              <bdi title={name}>{localValue(t, field, name)}</bdi> <b>{count}</b>
            </span>
          ))}
        </>
      )}
    </div>
  )
}

export function Checklist({ record, onChange }: { record: Row; onChange: () => void }) {
  const t = useT(),
    [error, fail] = useState(''),
    [busy, set] = useState(false)
  const tasks = record.tasks as string[],
    done = (record.completed_tasks || []) as string[]
  if (!tasks.length) return null
  async function toggle(task: string) {
    set(true)
    try {
      const completed_tasks = done.includes(task)
        ? done.filter((item) => item !== task)
        : [...done, task]
      await request('incidents/' + record.id, { completed_tasks }, 'PATCH')
      onChange()
    } catch (err) {
      fail((err as Error).message)
    } finally {
      set(false)
    }
  }
  return (
    <section className="brief">
      <h3>
        <ListChecks />
        {t('Investigation tasks', 'مهام التحقيق')}{' '}
        <small>
          {done.length} / {tasks.length}
        </small>
      </h3>
      {tasks.map((task, i) => (
        <label key={i}>
          <input
            type="checkbox"
            disabled={busy}
            checked={done.includes(task)}
            onChange={() => void toggle(task)}
          />
          {task}
        </label>
      ))}
      {error && <p role="alert">{error}</p>}
    </section>
  )
}

export function Exercise({ record: r }: { record: Row }) {
  const t = useT()
  const steps = (r.steps || []) as string[],
    expected = (r.expected || []) as string[]
  const questions = (r.questions ?? [r.question]) as string[]
  return (
    <section className="exercise">
      <div className="brief">
        <h3>
          <BookOpen />
          {t('Assignment', 'المهمة')}
        </h3>
        <strong>{fmt(r.task)}</strong>
        {!!r.guide && <p>{fmt(r.guide)}</p>}
      </div>
      <h3>{t('Investigation steps', 'خطوات التحقيق')}</h3>
      <ol>
        {steps.map((step, i) => (
          <li key={i}>{step}</li>
        ))}
      </ol>
      <h3>{t('Check your reasoning', 'اختبر استنتاجاتك')}</h3>
      <ul>
        {questions.map((q, i) => (
          <li key={i}>{fmt(q)}</li>
        ))}
      </ul>
      <details>
        <summary>
          <CheckCircle2 />
          {t('Reveal reference answer', 'عرض الإجابة المرجعية')}
        </summary>
        <ol>
          {((r.answers ?? [r.answer]) as string[]).map((a, i) => (
            <li key={i}>{fmt(a)}</li>
          ))}
        </ol>
        {!!expected.length && (
          <>
            <h3>{t('Expected detections', 'نتائج الكشف المتوقعة')}</h3>
            <ul>
              {expected.map((item, i) => (
                <li key={i}>{fmt(item)}</li>
              ))}
            </ul>
          </>
        )}
        <h3>{t('Sample report', 'تقرير نموذجي')}</h3>
        <p>{fmt(r.report)}</p>
      </details>
    </section>
  )
}
export function Evidence({ record: r }: { record: Row }) {
  const t = useT()
  return (
    <section className="brief">
      <h3>
        <Fingerprint />
        {t('Intake fingerprint', 'بصمة الاستلام')} · SHA-256
      </h3>
      <code dir="ltr">{fmt(r.sha256)}</code>
      <h3>
        <ShieldCheck />
        {t('Custody history', 'سجل الحيازة')}
      </h3>
      <div className="investigation">
        {(r.custody as Row[]).map((item, i) => (
          <div key={i}>
            <b>{fmt(item.action)}</b>
            <small>
              {fmt(item.time)} · {fmt(item.actor)}
            </small>
            {item.valid !== undefined && (
              <p>
                {item.valid
                  ? t('Digest verified', 'تم التحقق من البصمة')
                  : t('Integrity check failed', 'فشل التحقق من السلامة')}
              </p>
            )}
            {!!item.owner && (
              <p>
                {fmt(item.previous)} → {fmt(item.owner)}
              </p>
            )}
          </div>
        ))}
      </div>
    </section>
  )
}
