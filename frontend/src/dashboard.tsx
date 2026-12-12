import { useState } from 'react'
import {
  Activity,
  ArrowRight,
  BellRing,
  ClipboardList,
  Clock3,
  Monitor,
  Target,
} from 'lucide-react'
import {
  colors,
  date,
  number,
  severities,
  severityName,
  useData,
  useT,
  type Counts,
  type Overview,
  type Results,
  type Row,
} from './lib'
import { go } from './pages'
import { State, Table, Dialog } from './shared'

function AreaChart({ series, hours }: { series: Overview['series']; hours: string }) {
  const t = useT()
  const [hover, set] = useState<number | null>(null)
  const [key, change] = useState<'events' | 'alerts'>('events')
  const n = series.length,
    peak = Math.max(1, ...series.map((d) => d[key]))
  const unit = Math.pow(10, Math.max(0, Math.floor(Math.log10(peak / 4))))
  const step = Math.ceil(peak / (4 * unit)) * unit,
    max = step * 4
  const x = (i: number) => ((i + 0.5) * 1000) / n,
    y = (v: number) => 200 - (190 * v) / max
  const path = series.map((d, i) => (i ? 'L' : 'M') + x(i) + ' ' + y(d[key])).join(' ')
  const at = hover !== null ? series[hover] : null
  const when = (i: number) => date(series[i].time, +hours > 24)
  return (
    <section className="panel chart">
      <header>
        <h2>{t('Activity over time', 'النشاط بمرور الوقت')}</h2>
        <div className="toggle">
          {(['events', 'alerts'] as const).map((k) => (
            <button key={k} onClick={() => change(k)} aria-pressed={k === key}>
              {k === 'events' ? t('Events', 'الأحداث') : t('Alerts', 'التنبيهات')}
            </button>
          ))}
        </div>
      </header>
      {!n || series.every((d) => !d[key]) ? (
        <State empty />
      ) : (
        <div className="plot" dir="ltr">
          {[0, 1, 2, 3, 4].map((i) => (
            <span key={i} data-label={number(i * step)} style={{ top: y(i * step) / 2 + '%' }}>
              {number(i * step)}
            </span>
          ))}
          <svg viewBox="0 0 1000 200" preserveAspectRatio="none" aria-hidden>
            <defs>
              <linearGradient id="area" x1="0" x2="0" y1="0" y2="1">
                <stop stopColor="currentColor" stopOpacity=".32" />
                <stop offset="1" stopColor="currentColor" stopOpacity=".015" />
              </linearGradient>
            </defs>
            <path d={path + ' L' + x(n - 1) + ' 200 L' + x(0) + ' 200 Z'} fill="url(#area)" />
            <path
              d={path}
              fill="none"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinejoin="round"
              vectorEffect="non-scaling-stroke"
            />
          </svg>
          {series.map((d, i) => (
            <button
              key={d.time}
              aria-label={when(i) + ' · ' + key + ' ' + d[key]}
              style={{ left: (i * 100) / n + '%', width: 100 / n + '%' }}
              onMouseEnter={() => set(i)}
              onMouseLeave={() => set(null)}
              onBlur={() => set(null)}
              onFocus={() => set(i)}
              onClick={() =>
                go(key, {
                  since: d.time,
                  until:
                    series[i + 1]?.time ??
                    new Date(+new Date(d.time) + (+hours * 36e5) / n).toISOString(),
                })
              }
            >
              {i % Math.ceil(n / (+hours > 24 ? 3 : 6)) === 0 && (
                <small>
                  {+hours > 24
                    ? new Date(d.time).toLocaleDateString([], { month: 'short', day: 'numeric' })
                    : when(i)}
                </small>
              )}
            </button>
          ))}
          {at && hover !== null && (
            <div className="cursor" style={{ left: x(hover) / 10 + '%' }}>
              <b style={{ top: y(at[key]) / 2 + '%' }} />
              <div className={hover >= n / 2 ? 'flip' : ''}>
                {when(hover)}
                <strong>{number(at[key])}</strong>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  )
}

function Donut({ counts, hours }: { counts: Counts; hours: string }) {
  const t = useT()
  const total = severities.reduce((a, k) => a + (counts[k] || 0), 0)
  const [hover, set] = useState(-1)
  const arc = (i: number) => (100 * (counts[severities[i]] || 0)) / (total || 1)
  return (
    <section className="panel">
      <header>
        <h2>{t('Alert severity', 'خطورة التنبيهات')}</h2>
        <button className="link" onClick={() => go('alerts', { hours })}>
          {t('View all', 'عرض الكل')}
          <ArrowRight className="dir" />
        </button>
      </header>
      <div className="donut-row">
        <div className="ring">
          <svg viewBox="0 0 100 100" aria-hidden>
            <circle cx="50" cy="50" r="43" fill="none" stroke="var(--line)" strokeWidth="9" />
            {severities.map(
              (k, i) =>
                arc(i) > 0 && (
                  <circle
                    key={k}
                    cx="50"
                    cy="50"
                    r="43"
                    pathLength={100}
                    transform="rotate(-90 50 50)"
                    fill="none"
                    stroke={colors[i]}
                    strokeWidth={hover === i ? 12 : 9}
                    strokeDasharray={
                      Math.max(arc(i) * 0.8, arc(i) - (arc(i) === 100 ? 0 : 0.7)) + ' 100'
                    }
                    strokeDashoffset={-severities.slice(0, i).reduce((a, _, j) => a + arc(j), 0)}
                    onClick={() => go('alerts', { hours, severity: k })}
                    onMouseEnter={() => set(i)}
                    onMouseLeave={() => set(-1)}
                  />
                ),
            )}
          </svg>
          <span>
            <strong>{number(hover === -1 ? total : counts[severities[hover]] || 0)}</strong>
            {hover === -1 ? t('Alerts', 'تنبيهات') : severityName(t, severities[hover])}
          </span>
        </div>
        <div className="legend">
          {severities.map((k, i) => (
            <button
              key={k}
              onClick={() => go('alerts', { hours, severity: k })}
              onMouseEnter={() => set(i)}
              onMouseLeave={() => set(-1)}
              onFocus={() => set(i)}
              onBlur={() => set(-1)}
            >
              <i style={{ background: colors[i] }} />
              {severityName(t, k)}
              <b>{number(counts[k] || 0)}</b>
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}

export function Dashboard({
  data: d,
  hours,
  open,
}: {
  data: Overview
  hours: string
  open: (r: Row) => void
}) {
  const t = useT()
  const [stats, analyze] = useState(false)
  const mappings = useData<Results>('rules?limit=200')
  const alert = useData<Results>('alerts?limit=5&hours=' + hours)
  const bars = (items: Counts, isRule: boolean) => {
    const sorted = Object.entries(items)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5)
    return sorted.length ? (
      <div className="bars">
        {sorted.map(([k, v], i) => (
          <button
            key={k}
            onClick={() =>
              isRule ? go('alerts', { q: k, hours }) : go('events', { source: k, hours })
            }
          >
            <span>{k}</span>
            <b>{number(v)}</b>
            <i>
              <em
                style={{
                  width: (v * 100) / sorted[0][1] + '%',
                  background: ['var(--accent)', '#5ca7fc', '#998bfa', '#57c4df', '#8d9cb7'][i],
                }}
              />
            </i>
          </button>
        ))}
      </div>
    ) : (
      <State empty />
    )
  }
  return (
    <>
      <section className="kpis">
        {(
          [
            [
              Activity,
              t('Events', 'الأحداث'),
              d.period,
              number(d.total) + ' ' + t('all time', 'إجمالاً'),
              () => go('events', { hours }),
            ],
            [
              BellRing,
              t('Open alerts', 'تنبيهات مفتوحة'),
              d.open,
              d.mean_minutes === null
                ? t('Awaiting review', 'بانتظار المراجعة')
                : number(d.mean_minutes) + ' ' + t('min mean handling', 'دقيقة متوسط المعالجة'),
              () => go('alerts', { status: 'open', hours }),
            ],
            [
              ClipboardList,
              t('Active incidents', 'حوادث نشطة'),
              d.active,
              number(d.closed) + ' ' + t('closed', 'مغلقة'),
              () => go('incidents', { status: 'active' }),
            ],
            [
              Monitor,
              t('Registered assets', 'أصول مسجلة'),
              d.assets,
              number(Object.keys(d.sources).length) + ' ' + t('log sources', 'مصادر سجلات'),
              () => go('assets'),
            ],
          ] as const
        ).map(([Icon, name, value, caption, fn]) => (
          <button className="panel metric" key={name} onClick={fn}>
            <span>
              <Icon />
              {name}
            </span>
            <strong>{number(value)}</strong>
            <small>{caption}</small>
            <ArrowRight className="dir" />
          </button>
        ))}
      </section>
      <div className="grid">
        <AreaChart series={d.series} hours={hours} />
        <Donut counts={d.severity} hours={hours} />
        <section className="panel recent">
          <header>
            <h2>{t('Recent alerts', 'أحدث التنبيهات')}</h2>
            <button className="link" onClick={() => go('alerts', { hours })}>
              {t('View all', 'عرض الكل')}
              <ArrowRight className="dir" />
            </button>
          </header>
          {alert.data ? (
            <Table
              items={alert.data.items}
              fields={['title', 'severity', 'host', 'created_at']}
              open={open}
            />
          ) : (
            <State error={alert.error} />
          )}
        </section>
        <section className="panel">
          <header>
            <h2>{t('Events by source', 'الأحداث حسب المصدر')}</h2>
            <Activity />
          </header>
          {bars(d.sources, false)}
        </section>
        <section className="panel">
          <header>
            <h2>{t('Top detection rules', 'أبرز قواعد الكشف')}</h2>
            <Target />
          </header>
          {bars(d.top_rules, true)}
        </section>
        <section className="panel">
          <header>
            <h2>{t('Mapped techniques', 'التقنيات المرتبطة')}</h2>
            <Clock3 />
          </header>
          <div className="padded">
            <p>MITRE ATT&CK · {t('Rule mappings only', 'روابط القواعد فقط')}</p>
            <div className="mapping">
              {d.techniques.map((k) => (
                <button key={k} onClick={() => go('rules', { q: k })}>
                  <b>{k}</b>{' '}
                  {String(
                    mappings.data?.items.find((r) => r.technique === k && r.technique_name)
                      ?.technique_name ?? '',
                  )}
                  <ArrowRight className="dir" />
                </button>
              ))}
            </div>
          </div>
        </section>
      </div>
      <div className="actions tabs">
        <button onClick={() => analyze(true)}>
          <Activity />
          {t('Analyze activity · Experimental', 'تحليل النشاط · تجريبي')}
        </button>
      </div>
      {stats && <Statistics hours={hours} close={() => analyze(false)} />}
    </>
  )
}

function Statistics({ hours, close }: { hours: string; close: () => void }) {
  const t = useT()
  const { data, error } = useData<{
    activity: {
      baseline: number
      observed: number
      mad: number
      threshold: number
      review: boolean
    }
    top_types_last_5000: [string, number][]
  }>('statistics?hours=' + hours)
  return (
    <Dialog title={t('Activity analysis · Experimental', 'تحليل النشاط · تجريبي')} close={close}>
      {!data ? (
        <State error={error} />
      ) : (
        <>
          <p>
            {t(
              'The latest interval is compared with the previous 23. The threshold adds the greater of five events or three scaled median absolute deviations to the median. This estimate needs human review.',
              'نقارن أحدث فترة بالفترات الـ٢٣ السابقة. تُضاف للوسيط خمس أحداث أو ثلاثة انحرافات مطلقة وسيطة مقيسة، أيهما أكبر. يلزم تقييم النتيجة بشرياً.',
            )}
          </p>
          <dl>
            <div>
              <dt>{t('Latest interval', 'أحدث فترة')}</dt>
              <dd>{number(data.activity.observed)}</dd>
            </div>
            <div>
              <dt>{t('Median', 'الوسيط')}</dt>
              <dd>{number(data.activity.baseline)}</dd>
            </div>
            <div>
              <dt>{t('Threshold', 'الحد')}</dt>
              <dd>{number(data.activity.threshold)}</dd>
            </div>
            <div>
              <dt>{t('Above threshold', 'تجاوز الحد')}</dt>
              <dd>{data.activity.review ? t('Yes', 'نعم') : t('No', 'لا')}</dd>
            </div>
          </dl>
          <h3>
            {t(
              'Top types in up to 5,000 recent records',
              'الأنواع الأبرز في آخر ٥٠٠٠ سجل بحد أقصى',
            )}
          </h3>
          <div className="actions">
            {data.top_types_last_5000.map(([key, v]) => (
              <button
                key={key}
                onClick={() => {
                  go('events', { event_type: key })
                  close()
                }}
              >
                {key} · {number(v)}
              </button>
            ))}
          </div>
        </>
      )}
    </Dialog>
  )
}
