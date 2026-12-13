import { useEffect, useRef, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowRight,
  Clock3,
  CircleHelp,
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
import { go, names, pages, route } from './pages'
import { State } from './shared'
import { Retention } from './assurance'
import { importMessage } from './importMessages'
import { Dashboard } from './dashboard'
import { Editor, type Action } from './forms'
import { Details, List, Palette } from './views'
import { LearnButton, Lesson, localValue } from './learn'
import './style.css'
import { Help, Welcome, welcomeKey } from './help'
import './workspace.css'
import './help.css'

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
            <input dir="ltr" autoComplete="username" name="username" required autoFocus />
          </label>
          <label>
            {t('Password', 'كلمة المرور')}
            <input type="password" name="password" autoComplete="current-password" required />
          </label>
          {error && <p role="alert">{importMessage(t, error)}</p>}
          <button className="primary" disabled={busy} aria-busy={busy}>
            {busy ? t('Signing in…', 'جارٍ تسجيل الدخول…') : t('Sign in', 'تسجيل الدخول')}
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
    [trail, inspect] = useState<{ k: string; id: Row['id'] }[]>([]),
    [notice, announce] = useState(''),
    [action, edit] = useState<Action>()
  const detail = trail.at(-1)
  const [settings, tab] = useState(
    params.view === 'attempts' && ['Administrator', 'SOC Analyst'].includes(user.role)
      ? 'attempts'
      : 'reviews',
  )
  const [learn, setLearn] = useState(localStorage.learning === 'on')
  const [help, setHelp] = useState<'tour' | 'help' | null>(null)
  const [welcome, invite] = useState(() => !localStorage.getItem(welcomeKey))
  const dismiss = () => {
    localStorage.setItem(welcomeKey, 'seen')
    invite(false)
    document.querySelector('main')?.focus({ preventScroll: true })
  }
  const overview = page === 'overview',
    restricted =
      user.role === 'Viewer' && ['network', 'files', 'reports', 'evidence', 'lab'].includes(page)
  const health = useData<{ status: string; database: boolean }>(
    page === 'settings' ? 'health' : '',
    revision,
  )
  const { data, error } = useData<Overview>(overview ? 'overview?hours=' + hours : '', revision)
  const [, en, ar] = pages[page]
  const update = () => set((v) => v + 1)
  const open = (k: string, r: Row) => inspect((old) => [...old.slice(-15), { k, id: r.id }])
  const closeDetail = () => inspect([])
  const saved = () => {
    announce(t('Changes saved.', 'حُفظت التغييرات.'))
    update()
  }
  const opened = useRef(false)
  const currentMenu = useRef<HTMLButtonElement>(null)
  const menuToggle = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => announce(''), 4500)
    return () => window.clearTimeout(timer)
  }, [notice])
  useEffect(() => {
    if (mobile) currentMenu.current?.focus()
    else if (opened.current && !window.matchMedia('(min-width: 1051px)').matches)
      menuToggle.current?.focus()
    opened.current = mobile
  }, [mobile])
  useEffect(() => {
    const large = window.matchMedia('(min-width: 1051px)')
    const resetMenu = () => menu(false)
    large.addEventListener('change', resetMenu)
    const move = () => {
      const next = route()
      if (
        next.page === 'settings' &&
        next.params.view === 'attempts' &&
        ['Administrator', 'SOC Analyst'].includes(user.role)
      )
        tab('attempts')
      navigate(next)
      menu(false)
      inspect([])
      document.querySelector('main')?.focus({ preventScroll: true })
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
  }, [user.role])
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
          tabIndex={-1}
          aria-label={t('Dismiss menu', 'إغلاق القائمة')}
          onClick={() => menu(false)}
        />
      )}
      <aside>
        <Brand />
        <button
          ref={currentMenu}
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
            ref={menuToggle}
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
          <button className="quick" aria-keyshortcuts="Meta+k Control+k" onClick={() => pick(true)}>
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
          <button
            className="icon"
            aria-label={t('Help center', 'مركز المساعدة')}
            title={t('Help center', 'مركز المساعدة')}
            aria-haspopup="dialog"
            onClick={() => setHelp('help')}
          >
            <CircleHelp />
          </button>
          {tools}
        </div>
        <main id="content" tabIndex={-1}>
          <div className="heading">
            <div className="view-title">
              <h1>{overview ? t('Security overview', 'نظرة عامة على الأمن') : t(en, ar)}</h1>
              {overview && data && (
                <small>
                  {t('Through', 'حتى')}{' '}
                  {new Date(data.window_end).toLocaleString(t('en-GB', 'ar'), {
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
          <div className="save-notice" role="status" aria-atomic="true">
            {notice}
          </div>
          {overview && welcome && (
            <Welcome
              dismiss={dismiss}
              start={() => {
                dismiss()
                setHelp('tour')
              }}
            />
          )}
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
                  : importMessage(t, health.error) ||
                    t('Checking database…', 'جارٍ فحص قاعدة البيانات…')}{' '}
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
                  ['users', 'audit', 'imports', 'retention'].map((k, i) => (
                    <button aria-pressed={k === settings} key={k} onClick={() => tab(k)}>
                      {t(
                        ['Accounts', 'Audit trail', 'Imports', 'Retention'][i],
                        ['الحسابات', 'سجل التدقيق', 'الاستيراد', 'الاحتفاظ'][i],
                      )}
                    </button>
                  ))}
                <button
                  onClick={async () => {
                    if (!window.confirm(t('Sign out on every device, including this one?', 'تسجيل الخروج على جميع الأجهزة بما فيها هذا الجهاز؟'))) return
                    try {
                      await request('logout-all', {})
                      refresh()
                    } catch {
                      announce(t('Could not sign out. Try again.', 'تعذر تسجيل الخروج. حاول مجدداً.'))
                    }
                  }}
                >
                  <LogOut />
                  {t('Sign out everywhere', 'الخروج من جميع الأجهزة')}
                </button>
              </div>
              {(user.role === 'Administrator' ||
                settings === 'reviews' ||
                (settings === 'attempts' && user.role === 'SOC Analyst')) &&
                (settings === 'retention' ? (
                  <Retention />
                ) : (
                  <List key={settings} k={settings} p={{}} {...list} />
                ))}
            </>
          ) : (
            <List key={page + JSON.stringify(params)} k={page} p={params} {...list} />
          )}
        </main>
      </div>
      {help && <Help page={page} tour={help === 'tour'} close={() => setHelp(null)} />}
      {palette && <Palette close={() => pick(false)} open={open} />}
      {detail && (
        <Details
          key={detail.k + detail.id}
          {...detail}
          {...list}
          notice={notice}
          close={closeDetail}
          back={trail.length > 1 ? () => inspect((old) => old.slice(0, -1)) : undefined}
          onAccessSaved={() => {
            closeDetail()
            saved()
          }}
        />
      )}
      {action && (
        <Editor
          action={action}
          close={() => edit(undefined)}
          history={() => {
            edit(undefined)
            closeDetail()
            tab('attempts')
            go('settings')
            update()
          }}
          done={() => {
            if (['events', 'verify', 'rescan', 'seed', 'ioc', 'batch'].includes(action.key))
              update()
            else saved()
            if (['seed', 'password'].includes(action.key)) refresh()
          }}
        />
      )}
    </div>
  )
}
function App() {
  const [ar, toggle] = useState(() => {
      const hint = new URLSearchParams(location.search).get('lang')
      return hint === 'ar' || (hint !== 'en' && localStorage.lang === 'ar')
    }),
    [light, theme] = useState(localStorage.theme === 'light')
  const [user, set] = useState<User | null>(),
    [error, fail] = useState(''),
    [version, bump] = useState(0)
  const t: Lang = (en, arabic) => (ar ? arabic : en)
  const refresh = () => bump((n) => n + 1)
  useEffect(() => {
    const url = new URL(location.href)
    if (url.searchParams.has('lang')) {
      url.searchParams.delete('lang')
      history.replaceState(history.state, '', url)
    }
    const el = document.documentElement
    localStorage.lang = el.lang = ar ? 'ar' : 'en'
    el.dir = ar ? 'rtl' : 'ltr'
    localStorage.theme = el.dataset.theme = light ? 'light' : 'dark'
    // Browser validation bubbles normally follow the OS locale, not the console.
    const listeners = new AbortController()
    const validate = (event: Event) => {
      const field = event.target
      if (!(
        field instanceof HTMLInputElement ||
        field instanceof HTMLTextAreaElement ||
        field instanceof HTMLSelectElement
      ))
        return
      field.setCustomValidity('')
      if (event.type !== 'invalid' || field.validity.valid) return
      if (field.validity.valueMissing)
        field.setCustomValidity(ar ? 'هذا الحقل مطلوب.' : 'Complete this required field.')
      else if (field.validity.tooShort || field.validity.tooLong)
        field.setCustomValidity(ar ? 'تحقّق من طول النص المطلوب.' : 'Check the required length.')
      else if (field.validity.rangeOverflow || field.validity.rangeUnderflow)
        field.setCustomValidity(
          ar ? 'القيمة خارج النطاق المسموح.' : 'Value outside the allowed range.',
        )
      else
        field.setCustomValidity(
          ar ? 'راجع صيغة القيمة المدخلة.' : 'Check the format of this value.',
        )
    }
    for (const name of ['input', 'change', 'invalid'])
      document.addEventListener(name, validate, { capture: true, signal: listeners.signal })
    return () => listeners.abort()
  }, [light, ar])
  useEffect(() => {
    const reset = () => set(null)
    window.addEventListener('expired', reset)
    const c = new AbortController()
    request<User>('me', undefined, 'GET', c.signal)
      .then((u) => {
        fail('')
        if (!c.signal.aborted) set(u)
      })
      .catch((e) => {
        if (c.signal.aborted) return
        set(null)
        fail(e.message)
      })
    return () => {
      c.abort()
      window.removeEventListener('expired', reset)
    }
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
