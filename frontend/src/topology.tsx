import { fmt, number, useT, type Row } from './lib'

export function Topology({
  flows,
  packets,
  selected,
  select: set,
}: {
  flows: Row[]
  packets: Row[]
  selected: string
  select: (s: string) => void
}) {
  const t = useT()
  const links = flows
    .slice()
    .sort((a, b) => Number(b.packets) - Number(a.packets))
    .slice(0, 8)
  const group = (k: string) => [...new Set(links.map((f) => fmt(f[k])))]
  const left = group('source'),
    right = group('destination')
  const h = Math.max(1, left.length, right.length) * 42
  const offset = (items: string[], item: string) => (h * (items.indexOf(item) + 0.5)) / items.length
  const times = packets
    .filter((item) => !selected || [item.source, item.destination].includes(selected))
    .map((r) => Date.parse(String(r.timestamp)))
  const start = Math.min(...times),
    duration = Math.max(...times) - start
  const buckets = Array<number>(duration ? 16 : 1).fill(0)
  for (const timestamp of times)
    buckets[duration ? Math.min(15, Math.floor((16 * (timestamp - start)) / duration)) : 0]++
  if (!links.length) return null
  return (
    <>
      <h3>{t('Top connections', 'أبرز الاتصالات')}</h3>
      <p>
        {t(
          'Select an endpoint to filter the timeline and tables. Line width represents packet count.',
          'اختر طرفاً لتصفية الخط الزمني والجداول. تمثّل سماكة الخط عدد الحزم.',
        )}
      </p>
      <div className="graphLabel" dir="ltr">
        <span>{t('Source', 'المصدر')}</span>
        <span>{t('Destination', 'الوجهة')}</span>
      </div>
      <div className="topology" dir="ltr" style={{ height: h }}>
        {[left, right].map((items, i) => (
          <div key={i}>
            {items.map((name) => (
              <button
                key={name}
                title={name}
                aria-pressed={selected === name}
                onClick={() => set(selected === name ? '' : name)}
              >
                {name}
              </button>
            ))}
          </div>
        ))}
        <svg viewBox={'0 0 160 ' + h} preserveAspectRatio="none" aria-hidden>
          {links.map((f, i) => {
            const a = fmt(f.source),
              b = fmt(f.destination),
              y1 = offset(left, a),
              y2 = offset(right, b)
            return (
              <path
                key={i}
                d={'M 0 ' + y1 + ' C 80 ' + y1 + ' 80 ' + y2 + ' 160 ' + y2}
                fill="none"
                opacity={!selected || [a, b].includes(selected) ? 0.9 : 0.12}
                stroke={['var(--accent)', 'var(--blue)', 'var(--violet)', 'var(--muted)'][i % 4]}
                strokeWidth={1 + (3 * Number(f.packets)) / Number(links[0].packets)}
              />
            )
          })}
        </svg>
      </div>
      {times.length > 0 && (
        <>
          <h3>
            {t('Packet timeline', 'توقيت الحزم')} · {number(times.length)} {t('shown', 'معروضة')}
          </h3>
          <div className="timeline" dir="ltr">
            {buckets.map((n, i) => (
              <div
                key={i}
                title={number((i * duration) / buckets.length) + ' ms · ' + n}
                style={{ height: (n * 100) / Math.max(...buckets) + '%' }}
              >
                {n || ''}
              </div>
            ))}
          </div>
          <div className="protocol" dir="ltr">
            <small>+0 ms</small>
            <small>+{number(duration)} ms</small>
          </div>
        </>
      )}
    </>
  )
}
