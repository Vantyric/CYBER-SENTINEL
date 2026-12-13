import { useState, useSyncExternalStore } from 'react'
import { useT, type Row } from './lib'

// A voluntary self-check. Never persist answers, case IDs, usernames or scores.
const key = 'sentinel.lesson-checks.1'
const changed = 'sentinel:study'
const read = () => {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}
function subscribe(update: () => void) {
  window.addEventListener('storage', update)
  window.addEventListener(changed, update)
  return () => {
    window.removeEventListener('storage', update)
    window.removeEventListener(changed, update)
  }
}
export function checks(data: string | null) {
  try {
    const ids = data ? JSON.parse(data) : []
    if (Array.isArray(ids))
      return new Set<number>(ids.filter((id) => Number.isInteger(id) && id >= 1 && id <= 30))
  } catch {
    // Browser storage can be unavailable, stale or malformed.
  }
  return new Set<number>()
}
export function Study({ lesson, rows }: { lesson?: number; rows?: Row[] }) {
  const t = useT()
  const done = checks(useSyncExternalStore(subscribe, read, () => null))
  const [error, fail] = useState(false)
  function save(id: number) {
    const next = checks(read())
    if (next.has(id)) next.delete(id)
    else next.add(id)
    try {
      if (next.size) localStorage.setItem(key, JSON.stringify([...next]))
      else localStorage.removeItem(key)
      window.dispatchEvent(new Event(changed))
      fail(false)
    } catch {
      fail(true)
    }
  }
  if (rows?.length) {
    const available = rows.map((r) => Number(r.lesson)).filter((n) => n >= 1 && n <= 30)
    if (!available.length) return null
    const total = available.filter((n) => done.has(n)).length
    return (
      <div className="study-tracker">
        <strong>
          {t('Self-checks', 'مراجعة ذاتية')}{' '}
          <bdi dir="ltr">
            {total} / {available.length}
          </bdi>
        </strong>
        <progress
          value={total}
          max={available.length}
          aria-label={t('Checked lessons', 'التمارين المراجعة')}
        />
        <small>
          {t('For available lessons in this browser', 'للتمارين المتاحة في هذا المتصفح')}
        </small>
      </div>
    )
  }
  if (!lesson || !Number.isInteger(lesson) || lesson < 1 || lesson > 30) return null
  return (
    <div className="study-check">
      <label>
        <input type="checkbox" checked={done.has(lesson)} onChange={() => save(lesson)} />
        {t(
          'I compared my evidence and conclusion with the reference.',
          'قارنت أدلتي واستنتاجي بالإجابة المرجعية.',
        )}
      </label>
      <small>
        {t(
          'Optional. Saves the lesson number for this browser, shared across local accounts. Uncheck to remove.',
          'اختياري. يحفظ رقم التمرين في هذا المتصفح لجميع الحسابات المحلية. أزل العلامة لحذفه.',
        )}
      </small>
      {error && (
        <p role="alert">{t('Could not save in this browser.', 'تعذّر الحفظ في هذا المتصفح.')}</p>
      )}
    </div>
  )
}
