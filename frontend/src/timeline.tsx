import { localValue } from './learn'
import { useState } from 'react'
import { fmt, useT, type Row } from './lib'
import { Pages, State } from './shared'

function EventText({ text }: { text: string }) {
  const t = useT()
  const marker = ' · ingested '
  const at = text.lastIndexOf(marker)
  if (at < 0) return <bdi>{text}</bdi>
  return (
    <>
      <bdi>{text.slice(0, at)}</bdi>
      {t(' · ingested ', ' · وقت الاستيراد ')}
      <bdi dir="ltr">{text.slice(at + marker.length)}</bdi>
    </>
  )
}

export function Timeline({ entries }: { entries: Row[] }) {
  const t = useT()
  const [q, set] = useState(''),
    [window, setWindow] = useState(''),
    [kind, setKind] = useState(''),
    [page, paginate] = useState(1)
  const ordered = entries
    .slice()
    .sort((a, b) => Date.parse(String(b.time)) - Date.parse(String(a.time)))
  const kinds = [...new Set(ordered.map((x) => String(x.kind)))]
  const latest = Date.parse(String(ordered[0]?.time))
  const filtered = ordered.filter((entry) => {
    if (kind && kind !== entry.kind) return false
    if (window && latest - Date.parse(String(entry.time)) > Number(window) * 60000) return false
    return JSON.stringify(entry).toLowerCase().includes(q.toLowerCase())
  })
  return (
    <section className="case-history">
      <h3>{t('Investigation timeline', 'التسلسل الزمني للتحقيق')}</h3>
      <div className="actions">
        <input
          type="search"
          aria-label={t('Find an entry', 'بحث في التسلسل')}
          value={q}
          placeholder={t('Find an entry…', 'بحث في التسلسل…')}
          onChange={(e) => {
            set(e.target.value)
            paginate(1)
          }}
        />
        <select
          value={kind}
          aria-label={t('Entry type', 'نوع القيد')}
          onChange={(e) => {
            setKind(e.target.value)
            paginate(1)
          }}
        >
          <option value="">{t('All types', 'كل الأنواع')}</option>
          {kinds.map((v) => (
            <option key={v} value={v}>
              {localValue(t, 'kind', v)}
            </option>
          ))}
        </select>
        <select
          value={window}
          aria-label={t('Zoom from latest entry', 'تكبير من أحدث قيد')}
          onChange={(e) => {
            setWindow(e.target.value)
            paginate(1)
          }}
        >
          <option value="">{t('Full timeline', 'السجل الكامل')}</option>
          <option value="1440">{t('Latest 24 hours', 'آخر ٢٤ ساعة')}</option>
          <option value="60">{t('Latest hour', 'آخر ساعة')}</option>
          <option value="5">{t('Latest 5 minutes', 'آخر ٥ دقائق')}</option>
        </select>
      </div>
      <small>
        {t(
          'Windows end at the newest entry. Local time in',
          'تنتهي الفترة بأحدث قيد. التوقيت المحلي في',
        )}{' '}
        {Intl.DateTimeFormat().resolvedOptions().timeZone}
      </small>
      <div className="investigation">
        {filtered.slice((page - 1) * 5, page * 5).map((item, i) => (
          <div key={i}>
            <b>{localValue(t, 'kind', fmt(item.kind))}</b>
            <small>
              <time dir="ltr" dateTime={String(item.time)} title={String(item.time)}>
                {new Date(String(item.time)).toLocaleString()}
              </time>{' '}
              · <bdi>{fmt(item.actor)}</bdi>
            </small>
            <p>
              <bdi>
                {item.kind === 'evidence' && item.added_event_ids ? (
                  t(
                    'Replay added supporting events. Prior decisions were retained.',
                    'أضافت إعادة الفحص أحداثاً داعمة وحُفظت القرارات السابقة.',
                  ) +
                  ' · ' +
                  fmt(item.added_event_ids)
                ) : item.kind === 'event' ? (
                  <EventText text={fmt(item.text)} />
                ) : (
                  localValue(t, String(item.kind), fmt(item.text))
                )}
              </bdi>
            </p>
          </div>
        ))}
      </div>
      {filtered.length ? (
        <Pages page={page} limit={5} total={filtered.length} set={paginate} />
      ) : (
        <State empty />
      )}
    </section>
  )
}
