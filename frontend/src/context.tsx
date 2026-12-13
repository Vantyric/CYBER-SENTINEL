import { Study } from './study'
import { useState } from 'react'
import { BookOpen, CheckCircle2, Fingerprint, ListChecks, ShieldCheck } from 'lucide-react'
import { fmt, number, request, useT, type Row } from './lib'
import { label } from './shared'
import { displayRow, localValue } from './learn'
import { importMessage } from './importMessages'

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
              'Use an isolated synthetic lab. Start with the links on each card or download its sample. Record your findings before revealing the answer.',
              'استخدم مختبراً اصطناعياً معزولاً. ابدأ بروابط كل بطاقة أو نزّل عيّنتها وسجّل استنتاجك قبل كشف الإجابة.',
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
      fail(importMessage(t, (err as Error).message))
    } finally {
      set(false)
    }
  }
  return (
    <section className="brief">
      <h3>
        <ListChecks />
        {t('Investigation tasks', 'مهام التحقيق')}{' '}
        <small dir="ltr">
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

type ExerciseFile = { name: string; text: string }
function download({ name, text }: ExerciseFile) {
  const url = URL.createObjectURL(new Blob([text], { type: 'application/octet-stream' }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function Exercise({ record }: { record: Row }) {
  const t = useT(),
    r = displayRow(t, record)
  const steps = (r.steps || []) as string[],
    samples = (r.files || []) as ExerciseFile[],
    commands = (r.commands || []) as string[]
  const questions = (r.questions ?? [r.question]) as string[]
  return (
    <section className="exercise">
      <div className="brief">
        <h3>
          <BookOpen />
          {t('Assignment', 'المهمة')}
          {!!r.level && <small>{fmt(r.level)}</small>}
        </h3>
        <strong>{fmt(r.task)}</strong>
        {!!r.description && <p>{fmt(r.description)}</p>}
        {!!samples.length && (
          <div className="actions">
            {samples.map((file) => (
              <button key={file.name} onClick={() => download(file)}>
                {t('Download sample', 'تنزيل العينة')} <bdi dir="ltr">{file.name}</bdi>
              </button>
            ))}
          </div>
        )}
      </div>
      <h3>{t('Investigation steps', 'خطوات التحقيق')}</h3>
      <ol>
        {steps.map((step, i) => (
          <li key={i}>{step}</li>
        ))}
      </ol>
      {!!commands.length && (
        <>
          <h3>{t('Local lab commands', 'أوامر المختبر المحلي')}</h3>
          {commands.map((command) => (
            <pre key={command} dir="ltr">
              {command}
            </pre>
          ))}
        </>
      )}
      <h3>{t('Check your reasoning', 'اختبر استنتاجاتك')}</h3>
      <ul>
        {questions.map((q, i) => (
          <li key={i}>{fmt(q)}</li>
        ))}
      </ul>
      {!!r.guide && (
        <p>
          <strong>{t('Hint', 'تلميح')}</strong> · {fmt(r.guide)}
        </p>
      )}
      {!!r.success && (
        <p>
          <strong>{t('Completion criterion', 'معيار الإكمال')}</strong> · {fmt(r.success)}
        </p>
      )}
      <details>
        <summary>
          <CheckCircle2 />
          {t('Reveal reference answer', 'عرض الإجابة المرجعية')}
        </summary>
        <h3>{t('Expected observations', 'المشاهدات المتوقعة')}</h3>
        <p>{fmt(r.expected_results ?? r.answer)}</p>
        {!!r.limitations && (
          <>
            <h3>{t('What remains uncertain', 'ما يبقى غير مؤكد')}</h3>
            <p>{fmt(r.limitations)}</p>
          </>
        )}
        {!r.lesson && Array.isArray(r.answers) && <p>{fmt(r.answers.slice(1))}</p>}
        <h3>{t('Sample report', 'تقرير نموذجي')}</h3>
        <p>{fmt(r.report)}</p>
        <Study lesson={Number(r.lesson)} />
      </details>
      <h3>{t('Related synthetic case and exhibits', 'الحادثة والمعروضات التدريبية المرتبطة')}</h3>
      {Number(r.lesson) > 10 && (
        <p>
          {t(
            'These links provide a comparison case. Use the steps above to obtain this exercise’s own results.',
            'توفر الروابط حادثة للمقارنة. اتبع الخطوات أعلاه للحصول على نتائج هذا التمرين نفسه.',
          )}
        </p>
      )}
      {Array.isArray(r.expected) &&
        Array.isArray(r.matched) &&
        r.expected.some((rule) => !(r.matched as unknown[]).includes(rule)) && (
          <p role="alert">
            {t(
              'The linked exhibit lacks one or more reference rules. Use a fresh lab with the default rules.',
              'يغيب عن المعروض بعض القواعد المرجعية. استخدم مختبراً جديداً بالقواعد الافتراضية.',
            )}
          </p>
        )}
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
            <b>{localValue(t, 'action', fmt(item.action))}</b>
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
                <bdi>{fmt(item.previous)}</bdi> <span>{t('→', '←')}</span>{' '}
                <bdi>{fmt(item.owner)}</bdi>
              </p>
            )}
          </div>
        ))}
      </div>
    </section>
  )
}
