import { useState, type FormEvent } from 'react'
import { LockKeyhole, RefreshCw } from 'lucide-react'
import { importMessage } from './importMessages'
import { fmt, number, request, useT, type Row } from './lib'

interface Access {
  manager: string | null
  readers: string[]
  editors: string[]
}

export function membership(f: FormData): Access {
  const group = (k: string) =>
    String(f.get(k) ?? '')
      .split(/[,،]/u)
      .map((s) => s.trim())
      .filter(Boolean)
  return {
    manager: String(f.get('manager') ?? '').trim() || null,
    readers: group('readers'),
    editors: group('editors'),
  }
}

export function Grants({ row, saved }: { row: Row; saved: () => void }) {
  const t = useT(),
    [busy, set] = useState(false),
    [error, fail] = useState('')
  const grants = row.access as Access | null
  const rights = [
    row.can_manage && t('Manage access', 'إدارة الوصول'),
    row.can_edit && t('Edit case', 'تعديل الحادثة'),
    row.can_edit_evidence && t('Manage evidence', 'إدارة الأدلة'),
  ].filter(Boolean)
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const update = membership(new FormData(event.currentTarget))
    if (
      update.manager !== grants?.manager &&
      !window.confirm(
        t(
          'Change the case manager? Your own access may end immediately.',
          'تغيير مدير الحادثة؟ قد تفقد صلاحيتك فوراً.',
        ),
      )
    )
      return
    set(true)
    fail('')
    try {
      await request('incidents/' + row.id + '/access', update, 'PATCH')
      saved()
    } catch (err) {
      fail((err as Error).message)
    } finally {
      set(false)
    }
  }
  return (
    <section className="brief permissions">
      <h3>
        <LockKeyhole />
        {t('Your case access', 'صلاحياتك في الحادثة')}
      </h3>
      <p>{rights.length ? rights.join(' · ') : t('Read only', 'للقراءة فقط')}</p>
      {row.can_manage === true && grants && (
        <details>
          <summary>{t('Manage access', 'إدارة الوصول')}</summary>
          <p>
            {t(
              'Administrators retain access. Assignment does not grant access. Use exact account names once each. Editors keep the limits of their workspace role.',
              'يحتفظ مديرو النظام بالوصول. لا يمنح تعيين المسؤول عضوية. اكتب اسم كل حساب بدقة مرة واحدة. يخضع المحررون لحدود دورهم في مساحة العمل.',
            )}
          </p>
          <form onSubmit={save}>
            <label>
              {t('Case manager', 'مدير الحادثة')}
              <input
                name="manager"
                dir="ltr"
                maxLength={64}
                defaultValue={grants.manager ?? ''}
                autoComplete="off"
                disabled={busy}
              />
            </label>
            <label>
              {t('Editors · comma-separated', 'المحررون · افصل بفاصلة')}
              <input
                name="editors"
                dir="ltr"
                defaultValue={grants.editors.join(', ')}
                autoComplete="off"
                disabled={busy}
              />
            </label>
            <label>
              {t('Readers · comma-separated', 'القرّاء · افصل بفاصلة')}
              <input
                name="readers"
                dir="ltr"
                defaultValue={grants.readers.join(', ')}
                autoComplete="off"
                disabled={busy}
              />
            </label>
            <p>
              {t(
                'Saving replaces the entire list. Removing a member also restricts future access to related reports. Only an administrator can leave all three fields empty for admin-only access.',
                'يستبدل الحفظ القائمة بأكملها. إزالة العضو تقيّد وصوله اللاحق إلى التقارير المرتبطة. لمدير النظام وحده إفراغ الحقول الثلاثة لحصر الوصول بمديري النظام.',
              )}
            </p>
            {error && <p role="alert">{importMessage(t, error)}</p>}
            <button className="primary" disabled={busy}>
              {busy ? t('Saving…', 'جارٍ الحفظ…') : t('Save access', 'حفظ الصلاحيات')}
            </button>
          </form>
        </details>
      )}
    </section>
  )
}

interface Selection {
  mode: 'rescan' | 'batch'
  selected: number
  limit: number
  truncated: boolean
  expected_hosts_truncated: boolean
}
export function Replay({ row }: { row: Row }) {
  const t = useT()
  const scope = row.replay as Selection | undefined
  if (!scope) return null
  const limited = scope.truncated || scope.expected_hosts_truncated
  return (
    <section className={'brief scope' + (limited ? ' limited' : '')}>
      <h3>
        <RefreshCw />
        {limited
          ? t('Context truncated', 'اقتُطع جزء من السياق')
          : t('Detection scope', 'نطاق الكشف')}
      </h3>
      <p>
        {scope.mode === 'rescan'
          ? t('Recent records selected for rescan', 'سجلات حديثة اختيرت لإعادة الفحص')
          : t(
              'Prior records selected alongside this import',
              'سجلات سابقة اختيرت مع هذه الدفعة',
            )}{' '}
        <bdi dir="ltr">
          {number(scope.selected)} / {number(scope.limit)}
        </bdi>{' '}
        ·{' '}
        {t(
          'Up to 200 expected hosts are checked separately.',
          'يُفحص حتى 200 جهاز متوقع الإرسال بشكل منفصل.',
        )}
      </p>
      {scope.truncated && (
        <p>
          {t(
            'Some older insertions fell outside the limit. Missing links may need a focused review.',
            'تجاوزت بعض الإدخالات الأقدم الحد. قد تحتاج الروابط الناقصة إلى مراجعة مخصّصة.',
          )}
        </p>
      )}
      {scope.expected_hosts_truncated && (
        <p>
          {t(
            'The list of expected hosts exceeded 200. Some hosts were omitted.',
            'تجاوز عدد الأجهزة المتوقعة 200، فاستُبعد بعضها.',
          )}
        </p>
      )}
      {row.evidence_policy === 'cumulative' && (
        <p>
          {t(
            'The event list retains earlier support. The last enrichment matched these IDs',
            'تحتفظ قائمة الأحداث بالأدلة السابقة. عند آخر إضافة طابقت هذه الأرقام',
          )}{' '}
          <bdi dir="ltr">{fmt(row.matched_event_ids)}</bdi>.
        </p>
      )}
    </section>
  )
}
