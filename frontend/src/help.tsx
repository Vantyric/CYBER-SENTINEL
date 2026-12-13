import { useState } from 'react'
import { ArrowRight, BookOpenText, Compass, ExternalLink, Lightbulb, Search } from 'lucide-react'
import { useT } from './lib'
import { lessons } from './learn'
import { go, names, pages, type Page } from './pages'
import { Dialog } from './shared'

// Both languages are searched even if the console currently shows only one.
const examples: Record<Page, [string, string]> = {
  overview: [
    'Switch to six hours and select an activity interval. If the graph is empty, widen the range. The case queue and inventory cover all dates.',
    'اختر آخر ست ساعات وافتح فترة على مخطط النشاط. إذا كان الرسم فارغاً فوسّع الفترة. تشمل قائمة الحوادث والجرد كل التواريخ.',
  ],
  events: [
    'In the lab search for host:auth-01 event_type:login_failed. Filters combine. Remove a filter chip to broaden the results. Check Import history before retrying a rejected file.',
    'في المختبر ابحث عن host:auth-01 event_type:login_failed. تعمل المرشحات معاً. أزل أحدها لتوسيع النتائج وراجع سجل الاستيراد قبل إعادة رفع ملف مرفوض.',
  ],
  alerts: [
    'Filter by a rule ID such as CS-001, open a row and follow its event IDs. If changing severity, include a reason. A linked case may limit editing.',
    'رشّح برقم قاعدة مثل CS-001 وافتح الصف ثم تتبّع أرقام الأحداث. أضف سبباً عند تغيير الخطورة. قد تقيّد الحادثة المرتبطة إمكانية التعديل.',
  ],
  incidents: [
    'Open a lab case and inspect its tasks. Compare the timeline with an alert before writing a decision. An owner label does not grant access. Ask the case manager to review membership.',
    'افتح حادثة تدريبية وراجع مهامها. قارن التسلسل الزمني بالتنبيه قبل تسجيل القرار. اسم المسؤول لا يمنح صلاحية الدخول. اطلب من مدير الحادثة مراجعة العضوية.',
  ],
  hunts: [
    'In Events, save a search for host:auth-01. Open it here and run the hunt. If it returns nothing, inspect the time filter and spelling. Only promote the IDs you reviewed.',
    'احفظ بحثاً عن host:auth-01 في الأحداث. افتحه هنا وشغّله. عند غياب النتائج راجع الفترة والتهجئة. حوّل الأرقام التي راجعتها فقط إلى حادثة.',
  ],
  network: [
    'Open a lab capture and compare protocols and endpoints. For imports use authorized PCAP or PCAPNG enhanced packets with Ethernet or raw IP. Unsupported records may require a different export.',
    'افتح عينة المختبر وقارن البروتوكولات والأطراف. استورد PCAP أو حزم PCAPNG المحسّنة المصرح بها من نوع Ethernet أو IP الخام. قد تحتاج صيغة تصدير مختلفة للسجلات غير المدعومة.',
  ],
  indicators: [
    'Find an IP indicator and inspect its matching event IDs. An indicator of compromise (IOC) is a lead. Inactive or expired entries do not trigger active matching.',
    'ابحث عن مؤشر IP وراجع أرقام الأحداث المطابقة. مؤشر الاختراق (IOC) قرينة تحتاج إلى تحقق. لا تشارك الإدخالات المعطلة أو المنتهية في الكشف النشط.',
  ],
  evidence: [
    'On a training copy, compare the intake digest, verification result and custody log. If the digest changes, preserve both copies and record the discrepancy. Never overwrite the original.',
    'قارن بصمة الاستلام ونتيجة التحقق وسجل الحيازة لنسخة تدريبية. عند اختلاف البصمات احتفظ بالنسختين ووثّق الفرق. لا تستبدل الأصل.',
  ],
  files: [
    'Inspect one harmless sample and compare the reported type with the header. A missing YARA match cannot establish safety. Check worker status and rule selection.',
    'راجع عيّنة سليمة وقارن النوع المبلّغ عنه بالترويسة. غياب مطابقة YARA لا يثبت السلامة. تحقّق من حالة المعالج والقواعد المختارة.',
  ],
  rules: [
    'Open CS-001 and compare its conditions with linked events. A replay is bounded. Inspect its selected count and truncation notice before drawing conclusions.',
    'افتح CS-001 وقارن شروطها بالأحداث المرتبطة. إعادة الفحص محدودة. راجع عدد السجلات المختارة وإشارة الاقتطاع قبل الاستنتاج.',
  ],
  assets: [
    'Find auth-01 and compare its last observation with Events. Check spelling and time zones if the host appears silent. The app does not poll devices.',
    'ابحث عن auth-01 وقارن آخر مشاهدة بسجل الأحداث. تحقّق من التهجئة والمنطقة الزمنية إذا بدا المصدر صامتاً. لا يتصل التطبيق بالأجهزة لفحصها.',
  ],
  reports: [
    'Create a report for a lab incident ID. Review the scope and references, then export HTML. If newer evidence is flagged, compare a fresh report with the original snapshot.',
    'أنشئ تقريراً برقم حادثة تدريبية. راجع نطاقه ومراجعه ثم صدّر HTML. إذا ظهرت أدلة أحدث فقارن تقريراً جديداً باللقطة الأصلية.',
  ],
  lab: [
    'Filter by Beginner, then Intermediate and Advanced. Start at lesson 1. Record the supporting IDs and an alternative explanation. If cards are missing, check case access or initialize a separate training space.',
    'ابدأ بمرشح المبتدئ ثم المتوسط فالمتقدم. ابدأ بالتمرين الأول وسجّل الأرقام الداعمة وتفسيراً بديلاً. عند غياب البطاقات راجع صلاحيات الحوادث أو هيّئ مختبراً مستقلاً.',
  ],
  settings: [
    'Check database availability and time zone. After a password change, sign in again. If a tab is missing, check your role. Administrators should preview retention before acting.',
    'تحقّق من توفر قاعدة البيانات والمنطقة الزمنية. سجّل الدخول مجدداً بعد تغيير كلمة المرور. إذا غاب تبويب فراجع دورك. على المسؤول معاينة سياسة الاحتفاظ قبل تنفيذها.',
  ],
}

export const journey: Page[] = ['overview', 'events', 'alerts', 'incidents', 'reports', 'lab']
export function topics(page: Page, value: string) {
  const normalize = (s: string) => s.toLowerCase().replace(/\u0640|[\u064b-\u0652]/gu, '')
  const terms = normalize(value).trim().split(/\s+/u)
  return [page, ...names.filter((k) => page !== k)].filter((k) => {
    const text = normalize([...pages[k].slice(1), ...lessons[k], ...examples[k]].join(' '))
    return terms.every((word) => text.includes(word))
  })
}
export const welcomeKey = 'sentinel.tour.1'
export function Welcome({ start, dismiss }: { start: () => void; dismiss: () => void }) {
  const t = useT()
  return (
    <section className="welcome" aria-label={t('Getting started', 'البداية')}>
      <Compass />
      <p>
        {t(
          'New here? Follow an investigation in six steps.',
          'أول زيارة؟ تتبّع تحقيقاً في ست خطوات.',
        )}
      </p>
      <div className="actions">
        <button className="primary" onClick={start}>
          {t('Start tour', 'ابدأ الجولة')}
        </button>
        <button onClick={dismiss}>{t('Skip tour', 'تخطَّ الجولة')}</button>
      </div>
    </section>
  )
}

export function Help({ page, tour, close }: { page: Page; tour: boolean; close: () => void }) {
  const t = useT()
  const [step, setStep] = useState<number | null>(tour ? 0 : null)
  const [q, search] = useState('')
  const matches = topics(page, q)
  const guide =
    'https://github.com/Vantyric/CYBER-SENTINEL/blob/main/docs/' +
    t('USER-GUIDE.md', 'USER-GUIDE.ar.md')
  function visit(next: Page) {
    close()
    go(next)
  }
  function topic(k: Page) {
    const [Icon, en, ar] = pages[k]
    const [title, titleAr, text, textAr] = lessons[k]
    return (
      <div className="topic">
        <h3>
          <Icon /> {t(en, ar)}
        </h3>
        <strong>{t(title, titleAr)}</strong>
        <p>{t(text, textAr)}</p>
        <div className="walk-example">
          <Lightbulb />
          <p>{t(...examples[k])}</p>
        </div>
        <button onClick={() => visit(k)}>
          {t('Open section', 'فتح القسم')} · {t(en, ar)} <ArrowRight className="dir" />
        </button>
      </div>
    )
  }
  return (
    <Dialog
      title={
        step === null
          ? t('Help center', 'مركز المساعدة')
          : t('Workspace tour', 'جولة في مساحة العمل')
      }
      close={close}
    >
      {step === null ? (
        <div className="help-center">
          <div className="actions">
            <button onClick={() => setStep(0)}>
              <Compass />
              {t('Replay tour', 'أعد الجولة')}
            </button>
            <a href={guide} target="_blank" rel="noreferrer">
              {t('User guide on GitHub', 'دليل المستخدم على GitHub')} <ExternalLink />
            </a>
          </div>
          <p>
            {t('Use', 'استخدم')} <BookOpenText />{' '}
            {t('Learning mode for short tips. Press', 'وضع التعلّم لنصائح قصيرة. اضغط')}{' '}
            <kbd dir="ltr">Ctrl / ⌘ K</kbd>{' '}
            {t('to find a section, event or incident.', 'للبحث عن قسم أو حدث أو حادثة.')}
          </p>
          <label className="search">
            <Search />
            <input
              type="search"
              autoFocus
              dir="auto"
              value={q}
              onChange={(e) => search(e.target.value)}
              placeholder={t('Search topics or terms…', 'ابحث في المواضيع والمصطلحات…')}
              aria-label={t('Search help', 'البحث في المساعدة')}
            />
          </label>
          <small role="status">
            {matches.length} {t(matches.length === 1 ? 'topic' : 'topics', 'موضوع')}
          </small>
          {matches.length === 0 && (
            <p>{t('Try a section name or clear the search.', 'جرّب اسم قسم أو امسح البحث.')}</p>
          )}
          {matches.map((k, i) => {
            const [Icon, en, ar] = pages[k]
            return (
              <details key={k} open={i === 0}>
                <summary>
                  <Icon />
                  {t(en, ar)}
                </summary>
                {topic(k)}
              </details>
            )
          })}
        </div>
      ) : (
        <div className="tour">
          <div aria-live="polite" aria-atomic="true">
            <span>
              {t('Step', 'الخطوة')}{' '}
              <bdi dir="ltr">
                {step + 1} / {journey.length}
              </bdi>
            </span>
            <div className="step-strip" aria-hidden>
              {journey.map((k, i) => (
                <i key={k} className={i <= step ? 'done' : ''} />
              ))}
            </div>
            {topic(journey[step])}
          </div>
          <div className="actions">
            <button onClick={close}>{t('Skip tour', 'تخطَّ الجولة')}</button>
            <button disabled={step === 0} onClick={() => setStep(step - 1)}>
              {t('Back', 'رجوع')}
            </button>
            <button
              className="primary"
              onClick={() => (step + 1 < journey.length ? setStep(step + 1) : close())}
            >
              {step + 1 < journey.length ? t('Next step', 'الخطوة التالية') : t('Finish', 'إنهاء')}
              <ArrowRight className="dir" />
            </button>
          </div>
        </div>
      )}
    </Dialog>
  )
}
