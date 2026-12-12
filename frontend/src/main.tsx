import { useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowRight,
  Clock3,
  Database,
  FlaskConical,
  Languages,
  LockKeyhole,
  LogOut,
  Menu,
  Moon,
  PanelLeft,
  RefreshCw,
  Search,
  Sun,
  Upload,
  X,
} from 'lucide-react'
import {
  Locale,
  request,
  useData,
  useT,
  type Lang,
  type Overview,
  type Row,
  type User,
} from './lib'
import { names, pages, route } from './pages'
import { State } from './shared'
import { Dashboard } from './dashboard'
import { Editor, type Action } from './forms'
import { Details, List, Palette } from './views'
import { LearnButton, Lesson, localValue } from './learn'
import './style.css'
import './workspace.css'

function Brand() {
  return (
    <div className="brand">
      <img width="35" height="38" src="/sentinel.svg" alt="" />
      <div>
        CYBER <b>SENTINEL</b>
      </div>
    </div>
  )
}
function Login({ done }: { done: () => void }) {
  const t = useT(),
    [error, fail] = useState(''),
    [busy, set] = useState(false)
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    fail('')
    set(true)
    try {
      await request('login', Object.fromEntries(new FormData(e.currentTarget)))
      done()
    } catch (e) {
      fail((e as Error).message)
    } finally {
      set(false)
    }
  }
  return (
    <main className="login">
      <section className="panel">
        <Brand />
        <h1>{t('Sign in', 'تسجيل الدخول')}</h1>
        <p>{t('Use your local analyst account.', 'استخدم حساب المحلل المحلي.')}</p>
        <form onSubmit={submit}>
          <label>
            {t('Username', 'اسم المستخدم')}
            <input autoComplete="username" name="username" required autoFocus />
          </label>
          <label>
            {t('Password', 'كلمة المرور')}
            <input type="password" name="password" autoComplete="current-password" required />
          </label>
          {error && <p role="alert">{error}</p>}
          <button className="primary" disabled={busy}>
            {t('Sign in', 'تسجيل الدخول')}
            <ArrowRight className="dir" />
          </button>
        </form>
      </section>
    </main>
  )
}

function Shell({
  user,
  refresh,
  tools,
}: {
  user: User
  refresh: () => void
  tools: React.ReactNode
}) {
  const t = useT(),
    [{ page, params }, navigate] = useState(route),
    [hours, period] = useState('24')
  const [mobile, menu] = useState(false),
    [compact, collapse] = useState(false),
    [palette, pick] = useState(false)
  const [revision, set] = useState(0),
    [detail, inspect] = useState<{ k: string; id: Row['id'] }>(),
    [action, edit] = useState<Action>()
  const [settings, tab] = useState('reviews')
  const [learn, setLearn] = useState(localStorage.learning === 'on')
  const overview = page === 'overview',
    restricted =
      user.role === 'Viewer' && ['network', 'files', 'reports', 'evidence'].includes(page)
  const health = useData<{ status: string; database: boolean }>(
    page === 'settings' ? 'health' : '',
    revision,
  )
  const { data, error } = useData<Overview>(overview ? 'overview?hours=' + hours : '', revision)
  const [, en, ar] = pages[page]
  const update = () => set((v) => v + 1)
  const open = (k: string, r: Row) => inspect({ k, id: r.id })
  useEffect(() => {
    const large = window.matchMedia('(min-width: 1051px)')
    const resetMenu = () => menu(false)
    large.addEventListener('change', resetMenu)
    const move = () => {
      navigate(route())
      menu(false)
      inspect(undefined)
      window.scrollTo(0, 0)
    }
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') menu(false)
      if (
        (e.ctrlKey || e.metaKey) &&
        e.key.toLowerCase() === 'k' &&
        !document.querySelector('dialog[open]')
      ) {
        e.preventDefault()
        pick(true)
      }
    }
    window.addEventListener('hashchange', move)
    window.addEventListener('keydown', key)
    return () => {
      large.removeEventListener('change', resetMenu)
      window.removeEventListener('hashchange', move)
      window.removeEventListener('keydown', key)
    }
  }, [])
  useEffect(() => {
    document.title = t(en, ar) + ' · Cyber Sentinel'
  }, [en, ar, t])
  const idx = names.indexOf(page)
  const groups = [
    t('Operations', 'العمليات'),
    t('Investigation', 'التحقيق'),
    t('Management', 'الإدارة'),
  ]
  const list = { open, edit, user, revision }
  return (
    <div className={'shell' + (compact ? ' compact' : '') + (mobile ? ' mobile' : '')}>
      <a
        href="#content"
        className="skip"
        onClick={(e) => {
          e.preventDefault()
          document.querySelector('main')!.focus()
        }}
      >
        {t('Skip navigation', 'تخطّي التنقل')}
      </a>
      {mobile && (
        <button
          className="shade"
          aria-label={t('Dismiss menu', 'إغلاق القائمة')}
          onClick={() => menu(false)}
        />
      )}
      <aside>
        <Brand />
        <button
          className="icon menu close"
          aria-label={t('Close', 'إغلاق')}
          onClick={() => menu(false)}
        >
          <X />
        </button>
        <nav aria-label={t('Workspace', 'مساحة العمل')}>
          {names.map((k, i) => {
            const [Icon, en, ar] = pages[k]
            return (
              <div key={k}>
                {[0, 4, 9].includes(i) && <h2>{groups[i === 0 ? 0 : i === 4 ? 1 : 2]}</h2>}
                <a
                  title={t(en, ar)}
                  aria-label={t(en, ar)}
                  aria-current={page === k ? 'page' : undefined}
                  onClick={() => menu(false)}
                  href={'#' + k}
                >
                  <Icon />
                  <span>{t(en, ar)}</span>
                </a>
              </div>
            )
          })}
        </nav>
        <footer>
          <b className="avatar">{user.username.slice(0, 2).toUpperCase()}</b>
          <span>
            <strong>{user.username}</strong>
            {localValue(t, 'role', user.role)}
          </span>
          <button
            className="icon"
            aria-label={t('Sign out', 'خروج')}
            onClick={async () => {
              try {
                await request('logout', {})
              } finally {
                refresh()
              }
            }}
          >
            <LogOut />
          </button>
        </footer>
      </aside>
      <div className="space" inert={mobile && window.matchMedia('(max-width: 1050px)').matches}>
        <div className="top">
          <button
            className="icon menu"
            aria-expanded={mobile}
            aria-label={t('Open menu', 'فتح القائمة')}
            onClick={() => menu(true)}
          >
            <Menu />
          </button>
          <button
            className="icon collapse"
            aria-label={t('Toggle sidebar', 'تبديل الشريط الجانبي')}
            onClick={() => collapse(!compact)}
          >
            <PanelLeft />
          </button>
          <span className="crumb">
            {groups[idx < 4 ? 0 : idx < 9 ? 1 : 2]} <b>/</b> <strong>{t(en, ar)}</strong>
          </span>
          <button className="quick" onClick={() => pick(true)}>
            <Search />
            <span>{t('Search workspace', 'بحث ضمن مساحة العمل')}</span>
            <kbd>⌘ K</kbd>
          </button>
          {user.training || data?.training ? (
            <span className="lab">
              <FlaskConical />
              {t('Synthetic lab', 'مختبر اصطناعي')}
            </span>
          ) : (
            <span className="lab">
              <Database />
              {t('Local data', 'بيانات محلية')}
            </span>
          )}
          <LearnButton
            enabled={learn}
            toggle={() => {
              localStorage.learning = learn ? 'off' : 'on'
              setLearn(!learn)
            }}
          />
          {tools}
        </div>
        <main id="content" tabIndex={-1}>
          <div className="heading">
            <div className="view-title">
              <h1>{overview ? t('Security overview', 'نظرة عامة على الأمن') : t(en, ar)}</h1>
              {overview && data && (
                <small>
                  {t('Through', 'حتى')}{' '}
                  {new Date(
                    +new Date(data.series[0]?.time) + Number(hours) * 3600000,
                  ).toLocaleString(t('en-GB', 'ar'), {
                    month: 'short',
                    day: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit',
                  })}{' '}
                  · {Intl.DateTimeFormat().resolvedOptions().timeZone}
                </small>
              )}
            </div>
            <div className="actions">
              {overview && (
                <label className="period">
                  <Clock3 />
                  <select
                    value={hours}
                    aria-label={t('Time range', 'الفترة الزمنية')}
                    onChange={(e) => period(e.target.value)}
                  >
                    <option value="6">{t('Last 6 hours', 'آخر ٦ ساعات')}</option>
                    <option value="24">{t('Last 24 hours', 'آخر ٢٤ ساعة')}</option>
                    <option value="168">{t('Last 7 days', 'آخر ٧ أيام')}</option>
                    <option value="720">{t('Last 30 days', 'آخر ٣٠ يوماً')}</option>
                  </select>
                </label>
              )}
              <button className="refresh" aria-label={t('Refresh', 'تحديث')} onClick={update}>
                <RefreshCw />
              </button>
              {overview && ['Administrator', 'SOC Analyst'].includes(user.role) && (
                <button
                  className="primary"
                  onClick={() =>
                    edit({ key: 'events', title: t('Import logs', 'استيراد السجلات') })
                  }
                >
                  <Upload />
                  {t('Import logs', 'استيراد السجلات')}
                </button>
              )}
            </div>
          </div>
          {learn && <Lesson page={page} />}
          {overview ? (
            data ? (
              <Dashboard data={data} hours={hours} open={(r) => open('alerts', r)} />
            ) : (
              <State error={error} />
            )
          ) : restricted ? (
            <State error={t('Analyst access required.', 'يلزم حساب محلل.')} />
          ) : page === 'settings' ? (
            <>
              <div className="panel system">
                <Database />{' '}
                {health.data?.database
                  ? t('Database available', 'قاعدة البيانات متاحة')
                  : health.error || t('Checking database…', 'جارٍ فحص قاعدة البيانات…')}{' '}
                · {Intl.DateTimeFormat().resolvedOptions().timeZone}
              </div>
              <div className="actions tabs">
                <button
                  onClick={() =>
                    edit({ key: 'password', title: t('Change password', 'تغيير كلمة المرور') })
                  }
                >
                  <LockKeyhole />
                  {t('Change password', 'تغيير كلمة المرور')}
                </button>
                <button aria-pressed={settings === 'reviews'} onClick={() => tab('reviews')}>
                  {t('Configuration reviews', 'مراجعات الإعدادات')}
                </button>
                {['Administrator', 'SOC Analyst'].includes(user.role) && (
                  <button aria-pressed={settings === 'attempts'} onClick={() => tab('attempts')}>
                    {t('Import history', 'سجل الاستيراد')}
                  </button>
                )}
                {user.role === 'Administrator' &&
                  ['users', 'audit', 'imports'].map((k, i) => (
                    <button aria-pressed={k === settings} key={k} onClick={() => tab(k)}>
                      {t(
                        ['Accounts', 'Audit trail', 'Imports'][i],
                        ['الحسابات', 'سجل التدقيق', 'الاستيراد'][i],
                      )}
                    </button>
                  ))}
              </div>
              {(user.role === 'Administrator' ||
                settings === 'reviews' ||
                (settings === 'attempts' && user.role === 'SOC Analyst')) && (
                <List key={settings} k={settings} p={{}} {...list} />
              )}
            </>
          ) : (
            <List key={page + JSON.stringify(params)} k={page} p={params} {...list} />
          )}
        </main>
      </div>
      {palette && <Palette close={() => pick(false)} open={open} />}
      {detail && (
        <Details
          key={detail.k + detail.id}
          {...detail}
          {...list}
          close={() => inspect(undefined)}
        />
      )}
      {action && (
        <Editor
          action={action}
          close={() => edit(undefined)}
          done={() => {
            update()
            if (['seed', 'password'].includes(action.key)) refresh()
          }}
        />
      )}
    </div>
  )
}
function App() {
  const [ar, toggle] = useState(localStorage.lang === 'ar'),
    [light, theme] = useState(localStorage.theme === 'light')
  const [user, set] = useState<User | null>(),
    [error, fail] = useState(''),
    [version, bump] = useState(0)
  const t: Lang = (en, arabic) => (ar ? arabic : en)
  const refresh = () => bump((n) => n + 1)
  useEffect(() => {
    const el = document.documentElement
    localStorage.lang = el.lang = ar ? 'ar' : 'en'
    el.dir = ar ? 'rtl' : 'ltr'
    localStorage.theme = el.dataset.theme = light ? 'light' : 'dark'
  }, [light, ar])
  useEffect(() => {
    const reset = () => set(null)
    window.addEventListener('expired', reset)
    request<User>('me')
      .then((u) => {
        fail('')
        set(u)
      })
      .catch((e) => {
        set(null)
        fail(e.message)
      })
    return () => window.removeEventListener('expired', reset)
  }, [version])
  const tools = (
    <>
      <button
        className="icon"
        aria-label={ar ? 'English' : 'العربية'}
        title={ar ? 'English' : 'العربية'}
        onClick={() => toggle(!ar)}
      >
        <Languages />
      </button>
      <button
        className="icon"
        aria-label={light ? t('Dark theme', 'الوضع الداكن') : t('Light theme', 'الوضع الفاتح')}
        onClick={() => theme(!light)}
      >
        {light ? <Moon /> : <Sun />}
      </button>
    </>
  )
  return (
    <Locale.Provider value={t}>
      {user ? (
        <Shell user={user} refresh={refresh} tools={tools} />
      ) : (
        <>
          <div className="tools">{tools}</div>
          {user === null ? <Login done={refresh} /> : <State error={error} />}
        </>
      )}
    </Locale.Provider>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
