import { ruleTitle, localValue } from './learn'
import { useState } from 'react'
import {
  Activity,
  ArrowRight,
  Clock3,
  Database,
  Globe,
  BellRing,
  ClipboardList,
  ScanLine,
  Monitor,
  Target,
} from 'lucide-react'
import {
  colors,
  date,
  number,
  query,
  severities,
  severityName,
  useData,
  useT,
  type Counts,
  type Overview,
  type ResponseTime,
  type Results,
  type Row,
} from './lib'
import { go } from './pages'
import { State, Table, Dialog } from './shared'

type Interval = { since: string; until: string }
function AreaChart({
  series,
  hours,
  end,
}: {
  series: Overview['series']
  hours: string
  end: string
}) {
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
  const index = series.findIndex((item) => item[key] === peak)
  const total = series.reduce((sum, item) => sum + item[key], 0)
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
        <>
          <div className="seriesStats">
            <span>
              <i />
              {t('Peak', 'الذروة')} <strong>{number(peak)}</strong> · {when(index)}
            </span>
            <span>
              {t('Mean', 'المتوسط')} <strong>{number(total / n)}</strong> /{' '}
              {+hours === 6
                ? t('15 min', '١٥ د')
                : +hours === 24
                  ? t('hour', 'ساعة')
                  : +hours === 168
                    ? t('7 h', '٧ س')
                    : t('30 h', '٣٠ س')}
            </span>
          </div>
          <div className={'plot ' + key} dir="ltr">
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
              {key === 'alerts' ? (
                series.map((d, i) => (
                  <rect
                    key={d.time}
                    x={x(i) - 320 / n}
                    y={y(d[key])}
                    width={640 / n}
                    height={200 - y(d[key])}
                    rx={2}
                    fill="currentColor"
                    opacity={hover === null || i === hover ? 0.95 : 0.45}
                  />
                ))
              ) : (
                <>
                  <path d={path + ' L' + x(n - 1) + ' 200 L' + x(0) + ' 200 Z'} fill="url(#area)" />
                  <path
                    d={path}
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.5"
                    strokeLinejoin="round"
                    vectorEffect="non-scaling-stroke"
                  />
                </>
              )}
            </svg>
            {key === 'events' && (
              <span
                aria-hidden
                className="peak"
                style={{ left: x(index) / 10 + '%', top: y(peak) / 2 + '%' }}
              />
            )}
            {series.map((d, i) => (
              <button
                key={d.time}
                aria-label={when(i) + ' · ' + localValue(t, 'resource', key) + ' ' + d[key]}
                style={{ left: (i * 100) / n + '%', width: 100 / n + '%' }}
                onMouseEnter={() => set(i)}
                onMouseLeave={() => set(null)}
                onBlur={() => set(null)}
                onFocus={() => set(i)}
                onClick={() =>
                  go(key, {
                    since: d.time,
                    until: series[i + 1]?.time ?? end,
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
                  <strong>
                    {number(at[key])} {key === 'events' ? t('events', 'حدث') : t('alerts', 'تنبيه')}
                  </strong>
                  <small>
                    {key === 'events' ? t('Alerts', 'تنبيهات') : t('Events', 'أحداث')} ·{' '}
                    {number(at[key === 'events' ? 'alerts' : 'events'])}
                  </small>
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </section>
  )
}

function Donut({ counts, period }: { counts: Counts; period: Interval }) {
  const t = useT()
  const total = severities.reduce((a, k) => a + (counts[k] || 0), 0)
  const [hover, set] = useState(-1)
  const arc = (i: number) => (100 * (counts[severities[i]] || 0)) / (total || 1)
  return (
    <section className="panel">
      <header>
        <h2>{t('Alert severity', 'خطورة التنبيهات')}</h2>
        <button className="link" onClick={() => go('alerts', period)}>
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
                    onClick={() => go('alerts', { ...period, severity: k })}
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
              onClick={() => go('alerts', { ...period, severity: k })}
              onMouseEnter={() => set(i)}
              onMouseLeave={() => set(-1)}
              onFocus={() => set(i)}
              onBlur={() => set(-1)}
            >
              <i style={{ background: colors[i] }} />
              {severityName(t, k)}
              <b>{number(counts[k] || 0)}</b>
              <small>{Math.round(arc(i))}%</small>
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}

function Spark({ values, bars }: { values: number[]; bars: boolean }) {
  const max = Math.max(1, ...values)
  const pts = values
    .map((v, i) => ((i + 0.5) * 100) / values.length + ',' + (32 - (29 * v) / max))
    .join(' ')
  return (
    <svg className="spark" viewBox="0 0 100 34" aria-hidden>
      {bars ? (
        values.map((v, i) => (
          <rect
            key={i}
            x={(i * 100) / values.length}
            y={32 - (29 * v) / max}
            width={68 / values.length}
            height={(29 * v) / max}
            rx=".7"
            fill="currentColor"
          />
        ))
      ) : (
        <>
          <polygon points={'0,34 ' + pts + ' 100,34'} fill="currentColor" opacity=".12" />
          <polyline
            points={pts}
            fill="none"
            stroke="currentColor"
            strokeWidth={2}
            strokeLinejoin="round"
          />
        </>
      )}
    </svg>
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
  const period = { since: d.series[0].time, until: d.window_end }
  const alert = useData<Results>('alerts?limit=5&' + query(period))
  const bars = (isRule: boolean) => {
    const sorted = (
      isRule
        ? d.detections.map((r) => ({ key: r.rule_id, title: ruleTitle(t, r.title), value: r.hits }))
        : Object.entries(d.sources).map(([key, value]) => ({ key, title: key, value }))
    )
      .sort((a, b) => b.value - a.value)
      .slice(0, 5)
    return sorted.length ? (
      <div className={'bars' + (isRule ? '' : ' sources')}>
        {sorted.map(({ key: k, value: v, title }, i) => (
          <button
            key={k}
            onClick={() =>
              isRule
                ? go('alerts', { rule_id: k, ...period })
                : go('events', { source: k, ...period })
            }
          >
            <span>
              <bdi>
                {isRule && <b>{k} · </b>}
                {title}
              </bdi>
            </span>
            <b>{number(v)}</b>
            {!isRule && <small>{Math.round((v / (d.period || 1)) * 100)}%</small>}
            <i>
              <em
                style={{
                  width: (v * 100) / sorted[0].value + '%',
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
              () => go('events', period),
            ],
            [
              BellRing,
              t('Open alerts', 'تنبيهات مفتوحة'),
              d.open,
              number(d.series.reduce((sum, b) => sum + b.alerts, 0)) +
                ' ' +
                t('in range', 'خلال الفترة'),
              () => go('alerts', { status: 'open', ...period }),
            ],
            [
              ClipboardList,
              t('Active incidents', 'حوادث نشطة'),
              d.active,
              number(d.closed) + ' ' + t('closed · all time', 'مغلقة · إجمالاً'),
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
        ).map(([Icon, name, value, caption, fn], index) => (
          <button className="panel metric" key={name} onClick={fn}>
            <span>
              <Icon />
              {name}
            </span>
            <strong>{number(value)}</strong>
            {index < 2 && (
              <Spark
                values={d.series.map((b) => (index === 0 ? b.events : b.alerts))}
                bars={index === 1}
              />
            )}
            {index > 1 && (
              <div className="micro" aria-hidden>
                {(index === 2
                  ? [d.active, d.closed]
                  : Object.values(d.sources)
                      .sort((a, b) => b - a)
                      .slice(0, 6)
                ).map((v, i) => (
                  <i key={i} style={{ flex: v, opacity: 1 - i * (index === 2 ? 0.7 : 0.14) }} />
                ))}
              </div>
            )}
            <small>{caption}</small>
            <ArrowRight className="dir" />
          </button>
        ))}
      </section>
      <div className="grid">
        <AreaChart series={d.series} hours={hours} end={d.window_end} />
        <Donut counts={d.severity} period={period} />
        <section className="panel recent">
          <header>
            <h2>
              {t('Recent alerts', 'أحدث التنبيهات')}
              {alert.data && (
                <small className="subset" dir="ltr">
                  {alert.data.items.length} / {number(alert.data.total)}
                </small>
              )}
            </h2>
            <button className="link" onClick={() => go('alerts', period)}>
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
          {bars(false)}
        </section>
        <section className="panel">
          <header>
            <h2>{t('Top detection rules', 'أبرز قواعد الكشف')}</h2>
            <Target />
          </header>
          {bars(true)}
        </section>
        <section className="panel">
          <header>
            <h2>{t('Mapped techniques', 'التقنيات المرتبطة')}</h2>
            <ScanLine />
          </header>
          <div className="padded">
            <p>
              MITRE ATT&CK ·{' '}
              <bdi dir="ltr">
                {d.mapped_rules} / {d.enabled_rules}
              </bdi>{' '}
              {t('enabled rules mapped', 'قواعد مفعّلة مرتبطة بتقنية')}
            </p>
            <div className="mapping">
              {d.techniques.map((k) => (
                <button key={k} onClick={() => go('rules', { technique: k, enabled: 'true' })}>
                  <b>{k}</b> {localValue(t, 'technique_name', d.technique_names[k])}
                  <ArrowRight className="dir" />
                </button>
              ))}
            </div>
          </div>
        </section>
      </div>
      <Workload data={d} />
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

function Workload({ data: d }: { data: Overview }) {
  const t = useT()
  const health = useData<{ database: boolean; status: string }>('health')
  const elapsed = (title: string, measure: ResponseTime) => (
    <div>
      <span>{title}</span>
      <strong>
        {measure.mean_minutes === null
          ? t('No sample', 'لا عينة')
          : number(measure.mean_minutes) + ' ' + t('min', 'دقيقة')}
      </strong>
      <small>
        {number(measure.samples)} {t('observations', 'مشاهدة')}
      </small>
    </div>
  )
  return (
    <section className="panel workload">
      <header>
        <h2>
          <Clock3 /> {t('Response times and queue', 'أوقات الاستجابة والمهام')}
        </h2>
        <button className="link" onClick={() => go('settings')}>
          <Database />
          {health.error || health.data?.database === false
            ? t('Check database', 'افحص قاعدة البيانات')
            : health.data?.database
              ? t('Database available', 'قاعدة البيانات متاحة')
              : t('Checking database…', 'جارٍ فحص قاعدة البيانات…')}
        </button>
      </header>
      <div className="times">
        {elapsed(t('Mean to first alert update', 'متوسط وقت أول تحديث للتنبيه'), d.first_update)}
        {elapsed(t('Mean to first case closure', 'متوسط وقت أول إغلاق للحادثة'), d.first_closure)}
        <button onClick={() => go('incidents', { status: 'active', until: d.queue_before })}>
          <span>{t('Active over 24 hours', 'نشطة منذ أكثر من يوم')}</span>
          <strong>{number(d.aged_active)}</strong>
          <small>
            {t('All incidents', 'جميع الحوادث')} <ArrowRight className="dir" />
          </small>
        </button>
        <button onClick={() => go('indicators')}>
          <span>{t('Local indicators', 'المؤشرات المحلية')}</span>
          <strong>{number(d.indicators)}</strong>
          <small>
            <Globe /> {t('All statuses', 'كل الحالات')} <ArrowRight className="dir" />
          </small>
        </button>
      </div>
      <p>
        {t(
          'Means include records created in the selected range with a recorded update or closure. Queue and inventory counts cover all dates you can see.',
          'يشمل المتوسط السجلات المنشأة خلال الفترة المحددة والتي سُجّل لها تحديث أو إغلاق. تشمل أعداد المهام والجرد كل التواريخ المتاحة لك.',
        )}
      </p>
    </section>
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
