import { useState } from 'react'
import { fmt, number, useT, type Row } from './lib'

export function Topology({ flows, packets }: { flows: Row[]; packets: Row[] }) {
  const t = useT(),
    [selected, set] = useState('')
  const links = flows
    .slice()
    .sort((a, b) => Number(b.packets) - Number(a.packets))
    .slice(0, 8)
  const group = (k: string) => [...new Set(links.map((f) => fmt(f[k])))]
  const left = group('source'),
    right = group('destination')
  const h = Math.max(1, left.length, right.length) * 42
  const offset = (items: string[], item: string) => (h * (items.indexOf(item) + 0.5)) / items.length
  const times = packets.map((r) => Date.parse(String(r.timestamp)))
  const start = Math.min(...times),
    duration = Math.max(...times) - start
  const buckets = Array<number>(duration ? 16 : 1).fill(0)
  for (const timestamp of times)
    buckets[duration ? Math.min(15, Math.floor((16 * (timestamp - start)) / duration)) : 0]++
  if (!links.length) return null
  return (
    <>
      <h3>{t('Top connections', 'أبرز الاتصالات')}</h3>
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
                stroke="currentColor"
                strokeWidth={1 + (3 * Number(f.packets)) / Number(links[0].packets)}
              />
            )
          })}
        </svg>
      </div>
      {packets.length > 0 && (
        <>
          <h3>
            {t('Packet timeline', 'توقيت الحزم')} · {number(packets.length)} {t('shown', 'معروضة')}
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
