import { importValue } from './importMessages'
import { Breakdown, Checklist, Evidence, Exercise } from './context'
import { localValue } from './learn'
import { Timeline } from './timeline'
import { Topology } from './topology'
import { useState } from 'react'
import { ChevronDown, FileText, Plus, Search, Settings2, ShieldCheck, Upload } from 'lucide-react'
import {
  api,
  fmt,
  number,
  query,
  severities,
  severityName,
  useData,
  useDelay,
  useT,
  type Params,
  type Results,
  type Row,
  type User,
} from './lib'
import { go, names, pages, type Page } from './pages'
import { type Action, resources, states } from './forms'
import { Dialog, Pages, State, Table, label } from './shared'

export const fields: Record<string, string[]> = {
  events: [
    'timestamp',
    'id',
    'event_type',
    'severity',
    'host',
    'source_type',
    'source_ip',
    'message',
  ],
  alerts: ['title', 'id', 'severity', 'status', 'host', 'owner', 'created_at'],
  incidents: ['title', 'severity', 'status', 'owner', 'created_at', 'id'],
  hunts: ['title', 'q', 'host', 'hours', 'created_at'],
  assets: ['host', 'os', 'address', 'criticality', 'environment', 'last_event'],
  rules: ['title', 'severity', 'kind', 'technique', 'version', 'enabled'],
  indicators: ['value', 'type', 'severity', 'confidence', 'source', 'status'],
  evidence: ['name', 'incident_id', 'owner', 'size', 'sha256', 'created_at'],
  network: ['name', 'packet_count', 'duration', 'size', 'created_at'],
  files: ['name', 'type', 'matches', 'entropy', 'size', 'created_at'],
  reviews: ['source', 'status', 'created_at'],
  attempts: [
    'id',
    'created_at',
    'format',
    'status',
    'actor',
    'accepted',
    'rejected',
    'duplicates',
    'alerts',
    'elapsed_ms',
  ],
  imports: ['format', 'accepted', 'rejected', 'duplicates', 'size', 'sha256', 'created_at'],
  users: ['username', 'role', 'enabled'],
  audit: ['actor', 'action', 'target', 'created_at'],
  lab: ['title', 'objective'],
  reports: ['title', 'resource', 'target_id', 'created_at'],
}
const can = (role: string, k: string) =>
  role === 'Administrator' ||
  (
    {
      'SOC Analyst': [
        'events',
        'reviews',
        'alerts',
        'incidents',
        'hunts',
        'assets',
        'network',
        'files',
        'reports',
      ],
      'Incident Responder': ['reviews', 'alerts', 'incidents', 'hunts', 'evidence', 'reports'],
      'Digital Forensics Analyst': ['network', 'files', 'evidence', 'reports'],
      'Threat Intelligence Analyst': ['indicators', 'hunts', 'reports'],
    } as Record<string, string[]>
  )[role]?.includes(k)
type Open = (resource: string, row: Row) => void
type Edit = (a: Action) => void
export function Palette({ close, open }: { close: () => void; open: Open }) {
  const [q, set] = useState(''),
    t = useT(),
    search = useDelay(q.trim())
  const url = search ? '?limit=4&q=' + encodeURIComponent(search) : ''
  const events = useData<Results>(url ? 'events' + url : ''),
    incidents = useData<Results>(url ? 'incidents' + url : '')
  const found = names.filter((k) =>
    pages[k].slice(1).join(' ').toLowerCase().includes(q.toLowerCase()),
  )
  return (
    <Dialog title={t('Quick search', 'بحث سريع')} close={close}>
      <input
        autoFocus
        type="search"
        aria-label={t('Search', 'بحث')}
        placeholder={t(
          'Find pages, events or incidents…',
          'ابحث في الصفحات أو الأحداث أو الحوادث…',
        )}
        value={q}
        onChange={(e) => set(e.target.value)}
      />
      <div className="palette">
        {found.map((k) => {
          const [Icon, en, ar] = pages[k]
          return (
            <button
              key={k}
              onClick={() => {
                go(k)
                close()
              }}
            >
              <Icon />
              {t(en, ar)}
            </button>
          )
        })}
        {[incidents, events].map(({ data, error }, i) => {
          const k = i ? 'events' : 'incidents'
          return (
            search && (
              <div key={k}>
                <h3>{t(pages[k][1], pages[k][2])}</h3>
                {!data ? (
                  <State error={error} />
                ) : data.items.length ? (
                  data.items.map((r) => (
                    <button
                      key={r.id}
                      onClick={() => {
                        close()
                        open(k, r)
                      }}
                    >
                      #{r.id} · {fmt(r.title || r.message || r.event_type)}
                    </button>
                  ))
                ) : (
                  <State empty />
                )}
              </div>
            )
          )
        })}
      </div>
    </Dialog>
  )
}

export function Exports({ k, p }: { k: string; p: Params }) {
  const t = useT()
  return (
    <details className="export">
      <summary>
        {t('Export', 'تصدير')}
        <ChevronDown />
      </summary>
      <div>
        {['json', 'csv', 'md', 'html', ...(k === 'indicators' ? ['stix'] : [])].map((format) => (
          <a key={format} href={api + 'export/' + k + '?' + query({ ...p, format })} download>
            {format.toUpperCase()}
          </a>
        ))}
      </div>
    </details>
  )
}
export function List({
  k,
  p,
  open,
  edit,
  user,
  revision,
}: {
  k: string
  p: Params
  open: Open
  edit: Edit
  user: User
  revision: number
}) {
  const t = useT(),
    [filters, set] = useState<Params>(() =>
      Object.fromEntries(Object.entries(p).filter(([k]) => k !== 'hunt')),
    ),
    [page, paginate] = useState(1)
  const [show, toggle] = useState(false)
  const params = useDelay(filters)
  const { data, error } = useData<Results>(
    k + '?' + query({ ...params, page: String(page) }),
    revision,
  )
  function update(key: string, v: string) {
    set({ ...filters, [key]: v })
    paginate(1)
  }
  const upload = ['events', 'network', 'files', 'evidence'].includes(k)
  const title = upload
    ? k === 'events'
      ? t('Import logs', 'استيراد سجلات')
      : k === 'network'
        ? t('Import PCAP', 'استيراد PCAP')
        : t('Import file', 'استيراد ملف')
    : k === 'lab'
      ? t('Load synthetic data', 'تحميل البيانات الاصطناعية')
      : k === 'rules'
        ? t('Import rule', 'استيراد قاعدة')
        : t('Create', 'إنشاء')
  const select = (key: string, list: string[]) => (
    <select
      aria-label={label(t, key)}
      value={filters[key] || ''}
      onChange={(e) => update(key, e.target.value)}
    >
      <option value="">{label(t, key)}</option>
      {list.map((v) => (
        <option value={v} key={v}>
          {key === 'severity'
            ? severityName(t, v)
            : key === 'hours'
              ? v + t(' h', ' س')
              : localValue(t, key, v)}
        </option>
      ))}
    </select>
  )
  return (
    <section className="panel listing">
      <div className="toolbar">
        <label className="search">
          <Search />
          <input
            type="search"
            aria-label={t('Search', 'بحث')}
            placeholder={
              k === 'events'
                ? t('Search text or field:value', 'ابحث بالنص أو الحقول')
                : t('Search…', 'بحث…')
            }
            value={filters.q ?? ''}
            onChange={(e) => update('q', e.target.value)}
          />
        </label>
        {fields[k].includes('severity') && select('severity', severities)}
        {states[k] && select('status', states[k])}
        {['events', 'alerts'].includes(k) && select('hours', ['1', '6', '24', '168', '720'])}
        <button
          className="icon"
          aria-label={t('Filters', 'المرشحات')}
          aria-expanded={show}
          onClick={() => toggle(!show)}
        >
          <Settings2 />
        </button>
        {k === 'events' && p.hunt && can(user.role, 'incidents') && (
          <button
            onClick={() =>
              edit({
                key: 'promote',
                title: t('Promote reviewed events', 'إنشاء حادثة للأحداث المراجعة'),
                defaults: { hunt: p.hunt, title: t('Hunt review', 'مراجعة البحث') + ' #' + p.hunt },
              })
            }
          >
            {t('Promote to case', 'إنشاء حادثة')}
          </button>
        )}
        {k === 'alerts' && can(user.role, k) && (
          <button
            onClick={() =>
              edit({ key: 'batch', title: t('Batch status update', 'تحديث جماعي للحالة') })
            }
          >
            {t('Batch update', 'تحديث جماعي')}
          </button>
        )}
        {k === 'rules' && can(user.role, 'alerts') && (
          <button onClick={() => edit({ key: 'rescan', title: t('Run rules', 'تشغيل القواعد') })}>
            {t('Run rules', 'تشغيل القواعد')}
          </button>
        )}
        {k === 'indicators' && can(user.role, k) && (
          <button
            onClick={() => edit({ key: 'ioc', title: t('Import indicators', 'استيراد المؤشرات') })}
          >
            CSV / JSON / STIX
          </button>
        )}
        {k === 'events' && can(user.role, 'hunts') && (
          <button
            onClick={() =>
              edit({ key: 'hunts', title: t('Save hunt', 'حفظ البحث'), defaults: filters })
            }
          >
            {t('Save hunt', 'حفظ البحث')}
          </button>
        )}
        {!['users', 'audit', 'imports', 'attempts', 'lab'].includes(k) && (
          <Exports k={k} p={params} />
        )}
        {can(user.role, k) && !['alerts', 'audit', 'imports', 'attempts'].includes(k) && (
          <button
            className="primary"
            onClick={() => edit({ title, key: k === 'lab' ? 'seed' : k })}
          >
            {upload ? <Upload /> : <Plus />}
            {title}
          </button>
        )}
      </div>
      {show && (
        <div className="toolbar">
          {['events', 'alerts', 'incidents'].includes(k) &&
            [
              ...(k === 'events'
                ? ['source', 'event_type', 'host']
                : k === 'alerts'
                  ? ['host', 'owner', 'rule_id']
                  : ['owner']),
              'since',
              'until',
            ].map((key) => (
              <input
                key={key}
                aria-label={label(t, key)}
                placeholder={
                  label(t, key) + (['since', 'until'].includes(key) ? ' · ISO 8601' : '')
                }
                value={filters[key] || ''}
                onChange={(e) => update(key, e.target.value)}
              />
            ))}
          <select
            aria-label={t('Order', 'الترتيب')}
            value={filters.order || 'desc'}
            onChange={(e) => update('order', e.target.value)}
          >
            <option value="desc">{t('Newest first', 'الأحدث أولاً')}</option>
            <option value="asc">{t('Oldest first', 'الأقدم أولاً')}</option>
          </select>
          <button
            onClick={() => {
              set({})
              paginate(1)
            }}
          >
            {t('Clear filters', 'مسح المرشحات')}
          </button>
        </div>
      )}
      {Object.values(filters).some(Boolean) && (
        <div className="chips">
          {Object.entries(filters).map(
            ([key, v]) =>
              v && (
                <button key={key} onClick={() => update(key, '')}>
                  {label(t, key)} · {v} ×
                </button>
              ),
          )}
        </div>
      )}
      {!data ? (
        <State error={error} />
      ) : (
        <>
          <Breakdown k={k} items={data.items} total={data.total} />
          <Table fields={fields[k]} items={data.items} open={(r) => open(k, r)} />
          <Pages page={page} set={paginate} total={data.total} />
        </>
      )}
    </section>
  )
}

function Records({ rows, cols }: { rows: Row[]; cols: string[] }) {
  const [q, set] = useState(''),
    [page, paginate] = useState(1),
    t = useT()
  const filtered = rows.filter((r) => JSON.stringify(r).toLowerCase().includes(q.toLowerCase()))
  return (
    <>
      <input
        type="search"
        aria-label={t('Filter records', 'تصفية السجلات')}
        placeholder={t('Filter records…', 'تصفية السجلات…')}
        value={q}
        onChange={(e) => {
          set(e.target.value)
          paginate(1)
        }}
      />
      <Table fields={cols} items={filtered.slice((page - 1) * 25, page * 25)} />
      <Pages page={page} total={filtered.length} set={paginate} />
    </>
  )
}
function Network({ r }: { r: Row }) {
  const t = useT(),
    protocols = Object.entries(r.protocols as Record<string, number>)
  const flows = r.flows as Row[]
  const [endpoint, select] = useState('')
  const filter = (rows: Row[]) =>
    endpoint
      ? rows.filter((item) => item.source === endpoint || item.destination === endpoint)
      : rows
  return (
    <>
      <h3>{t('Protocol distribution', 'توزيع البروتوكولات')}</h3>
      {protocols.map(([name, v]) => (
        <div className="protocol" key={name}>
          {name}
          <progress value={v} max={Number(r.packet_count)} />
          {number(v)}
        </div>
      ))}
      <Topology flows={flows} packets={r.packets as Row[]} selected={endpoint} select={select} />
      {endpoint && (
        <div className="chips">
          <button onClick={() => select('')}>{endpoint} ×</button>
        </div>
      )}
      {Array.isArray(r.tcp_streams) && r.tcp_streams.length > 0 && (
        <>
          <h3>{t('Reassembled TCP streams', 'تدفقات TCP المعاد بناؤها')}</h3>
          <p>
            {t(
              'Direction-specific sequence ranges. Missing or conflicting bytes limit interpretation.',
              'تسلسل مستقل لكل اتجاه. البيانات المفقودة أو المتعارضة تحدّ من التفسير.',
            )}
          </p>
          <Records
            key={'tcp' + endpoint}
            rows={filter(r.tcp_streams)}
            cols={[
              'source',
              'destination',
              'state',
              'segments',
              'unique_bytes',
              'gap_count',
              'missing_bytes',
              'overlap_bytes',
              'conflicting_bytes',
              'out_of_order',
              'source_port',
              'destination_port',
              'metadata',
            ]}
          />
        </>
      )}
      <h3>{t('Network flows', 'التدفقات')}</h3>
      <Records
        key={'flow' + endpoint}
        rows={filter(flows)}
        cols={[
          'source',
          'source_port',
          'destination',
          'destination_port',
          'protocol',
          'packets',
          'bytes',
        ]}
      />
      <h3>{t('Packets', 'الحزم')}</h3>
      <Records
        key={'packets' + endpoint}
        rows={filter(r.packets as Row[])}
        cols={[
          'number',
          'timestamp',
          'protocol',
          'source',
          'destination',
          'size',
          'dns',
          'http',
          'tls',
        ]}
      />
    </>
  )
}

export function Details({
  k,
  id,
  close,
  open,
  edit,
  user,
  revision,
}: {
  k: string
  id: Row['id']
  close: () => void
  open: Open
  edit: Edit
  user: User
  revision: number
}) {
  const [changes, refresh] = useState(0)
  const { data: r, error } = useData<Row>(k + '/' + encodeURIComponent(id), revision + changes),
    t = useT()
  const incident = t('Create incident', 'إنشاء حادثة')
  const links: Record<string, string> = {
    event_ids: 'events',
    alert_ids: 'alerts',
    incident_id: 'incidents',
    rule_id: 'rules',
    evidence_ids: 'evidence',
    related_ids: 'events',
    incident_ids: 'incidents',
    indicator_ids: 'indicators',
  }
  return (
    <Dialog
      title={
        names.includes(k as Page)
          ? t(pages[k as Page][1], pages[k as Page][2]) + ' #' + id
          : label(t, k) + ' #' + id
      }
      close={close}
      drawer
    >
      {!r ? (
        <State error={error} />
      ) : (
        <>
          <h3>
            {fmt(r.title || r.name || r.host || r.value || r.username || r.event_type || r.id)}
          </h3>
          <div className="actions">
            {k === 'attempts' &&
              r.background === true &&
              r.actor === user.username &&
              can(user.role, 'events') && (
                <button
                  className="primary"
                  onClick={() =>
                    edit({
                      key: 'events',
                      title: t('Import status', 'حالة الاستيراد'),
                      defaults: { follow_id: r.id, format: r.format },
                    })
                  }
                >
                  {t('Follow import', 'متابعة الاستيراد')}
                </button>
              )}
            {k === 'attempts' &&
              r.actor === user.username &&
              ['failed', 'partial', 'cancelled'].includes(String(r.status)) &&
              can(user.role, 'events') && (
                <button
                  className="primary"
                  onClick={() =>
                    edit({
                      key: 'events',
                      title: t('Retry import', 'إعادة الاستيراد'),
                      defaults: { retry_of: r.id, format: r.format },
                    })
                  }
                >
                  {t('Retry import', 'إعادة الاستيراد')}
                </button>
              )}
            {k === 'evidence' && (
              <a className="download" href={api + 'evidence/' + id + '/manifest'} download>
                {t('Export custody manifest', 'تصدير سجل الحيازة')}
              </a>
            )}
            {can(user.role, k) &&
              [
                'reviews',
                'rules',
                'alerts',
                'incidents',
                'users',
                'hunts',
                'assets',
                'indicators',
              ].includes(k) && (
                <button
                  className="primary"
                  onClick={() => edit({ key: k, title: t('Update', 'تحديث'), row: r })}
                >
                  {t('Update', 'تحديث')}
                </button>
              )}
            {['alerts', 'events'].includes(k) && !r.incident_id && can(user.role, 'incidents') && (
              <button
                onClick={() =>
                  edit({
                    key: 'incidents',
                    title: incident,
                    defaults: {
                      title: r.title ?? r.event_type,
                      severity: r.severity,
                      [k === 'alerts' ? 'alert_ids' : 'event_ids']: [r.id],
                    },
                  })
                }
              >
                {incident}
              </button>
            )}
            {['events', 'assets'].includes(k) && !!r.host && (
              <button
                onClick={() => {
                  go('events', { host: String(r.host) })
                  close()
                }}
              >
                {t('Related events', 'أحداث مرتبطة')}
              </button>
            )}
            {k === 'hunts' && (
              <button
                className="primary"
                onClick={() => {
                  go('events', {
                    hunt: String(id),
                    ...Object.fromEntries(
                      ['q', 'source', 'host', 'event_type', 'hours', 'severity', 'since', 'until']
                        .filter((f) => r[f])
                        .map((f) => [f, String(r[f])]),
                    ),
                  })
                  close()
                }}
              >
                {t('Run hunt', 'تشغيل البحث')}
              </button>
            )}
            {k === 'incidents' && can(user.role, 'evidence') && (
              <button
                onClick={() =>
                  edit({
                    key: 'evidence',
                    title: t('Add evidence', 'إضافة دليل'),
                    defaults: { incident_id: r.id },
                  })
                }
              >
                {t('Add evidence', 'إضافة دليل')}
              </button>
            )}
            {k === 'evidence' && can(user.role, k) && (
              <>
                <button
                  onClick={() =>
                    edit({
                      key: 'verify',
                      row: r,
                      title: t('Verify integrity', 'التحقق من السلامة'),
                    })
                  }
                >
                  <ShieldCheck />
                  {t('Verify', 'تحقق')}
                </button>
                <button
                  onClick={() =>
                    edit({ key: 'transfer', row: r, title: t('Transfer custody', 'نقل الحيازة') })
                  }
                >
                  {t('Transfer', 'نقل')}
                </button>
              </>
            )}
            {k === 'rules' && (
              <button
                onClick={() => {
                  go('alerts', { rule_id: String(id) })
                  close()
                }}
              >
                {t('View alerts', 'عرض التنبيهات')}
              </button>
            )}
            {resources.includes(k) && can(user.role, 'reports') && (
              <button
                onClick={() =>
                  edit({
                    key: 'reports',
                    title: t('Create report', 'إنشاء تقرير'),
                    defaults: {
                      resource: k,
                      title: r.title ?? r.name,
                      target_id: id,
                    },
                  })
                }
              >
                <FileText />
                {t('Report', 'تقرير')}
              </button>
            )}
            {k === 'reports' && (
              <>
                <Exports k="reports" p={{ q: 'id:' + id }} />
                <button onClick={() => window.print()}>{t('Print / PDF', 'طباعة / PDF')}</button>
              </>
            )}
          </div>
          {k === 'lab' && <Exercise record={r} />}
          {k === 'incidents' && can(user.role, 'incidents') && Array.isArray(r.tasks) && (
            <Checklist record={r} onChange={() => refresh((x) => x + 1)} />
          )}
          {k === 'evidence' && Array.isArray(r.custody) && <Evidence record={r} />}
          {k === 'alerts' && (
            <div className="brief">
              <h3>{t('Why this matched', 'سبب المطابقة')}</h3>
              <p>{fmt(r.reason)}</p>
            </div>
          )}
          {k === 'reports' && (
            <div className="brief">
              <h3>{t('Investigation brief', 'ملخص التحقيق')}</h3>
              <p>{fmt(r.summary ?? r.scope)}</p>
              <strong>{t('Recommendation', 'التوصية')}</strong>
              <p>{fmt(r.recommendation)}</p>
            </div>
          )}
          {k === 'network' && Array.isArray(r.flows) && <Network r={r} />}
          {k === 'incidents' && Array.isArray(r.timeline) && <Timeline entries={r.timeline} />}
          <dl>
            {Object.entries(r)
              .filter(
                ([key]) =>
                  ![
                    ...(k === 'lab'
                      ? ['task', 'steps', 'question', 'questions', 'answers', 'guide', 'expected']
                      : []),
                    ...(k === 'alerts' ? ['reason'] : []),
                    ...(k === 'reports' ? ['summary', 'recommendation'] : []),
                    ...(k === 'evidence' ? ['custody', 'sha256'] : []),
                    'packets',
                    'tcp_streams',
                    'flows',
                    'timeline',
                    'raw_event',
                    'answer',
                    'report',
                    'data',
                  ].includes(key),
              )
              .map(([key, v]) => (
                <div key={key}>
                  <dt>{label(t, key)}</dt>
                  <dd>
                    {v && links[key] ? (
                      (Array.isArray(v) ? v : [v]).map((n) => (
                        <button
                          key={n}
                          className="link"
                          onClick={() => open(links[key], { id: n })}
                        >
                          #{n}
                        </button>
                      ))
                    ) : typeof v === 'object' &&
                      v !== null &&
                      (!Array.isArray(v) || typeof v[0] === 'object') ? (
                      <pre>{JSON.stringify(v, null, 2)}</pre>
                    ) : k === 'attempts' || k === 'imports' ? (
                      <bdi>{importValue(t, key, v)}</bdi>
                    ) : (
                      localValue(t, key, fmt(v))
                    )}
                  </dd>
                </div>
              ))}
          </dl>
          {k === 'reports' && <pre>{JSON.stringify(r.data, null, 2)}</pre>}
          <details>
            <summary>JSON</summary>
            <pre dir="ltr">{JSON.stringify(r, null, 2)}</pre>
          </details>
        </>
      )}
    </Dialog>
  )
}
