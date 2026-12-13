import { describe, it, expect } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { Checklist, Exercise } from './context'
import { Timeline } from './timeline'
import { importMessage } from './importMessages'
import { displayRow, reportSummary } from './learn'
import { Locale, type Lang } from './lib'
import { Grants, membership, Replay } from './records'
import { filterLessons } from './views'

const ar: Lang = (_, v) => v
const en: Lang = (v) => v

describe('Case, course and detection displays', () => {
  it('isolates task counts and ingested timestamps in Arabic investigation details', () => {
    const time = '2026-12-13T00:10:11.000000+00:00'
    const event = {
      id: 1,
      text: '#1 lab · login · ingested ' + time,
      time,
      kind: 'event',
      actor: 'lab',
    }
    const html = renderToStaticMarkup(
      <Locale.Provider value={ar}>
        <Checklist record={{ id: 1, tasks: ['first', 'second'] }} onChange={() => {}} />
        <Timeline entries={[event]} />
      </Locale.Provider>,
    )
    expect(html).toContain('<small dir="ltr">0 / 2</small>')
    expect(html).toContain('وقت الاستيراد')
    expect(html).toContain('<bdi dir="ltr">' + time + '</bdi>')
    expect(html).toContain('<time dir="ltr"')
    expect(html).toContain('<bdi>lab</bdi>')
  })

  it('parses both commas without folding account names or silently discarding repeated grants', () => {
    const form = new FormData()
    expect(membership(form)).toEqual({ manager: null, editors: [], readers: [] })
    form.set('manager', ' Team.A ')
    form.set('editors', 'Team-B، analyst.2, analyst.2')
    form.set('readers', ' reader01, ')
    expect(membership(form)).toEqual({
      manager: 'Team.A',
      editors: ['Team-B', 'analyst.2', 'analyst.2'],
      readers: ['reader01'],
    })
  })

  it('displays only effective rights when access management is unavailable', () => {
    const row = {
      id: 1,
      can_manage: false,
      can_edit: false,
      access: { manager: 'Hidden', readers: [], editors: [] },
    }
    const html = renderToStaticMarkup(
      <Locale.Provider value={ar}>
        <Grants row={row} saved={() => {}} />
      </Locale.Provider>,
    )
    expect(html).toContain('للقراءة فقط')
    expect(html).not.toContain('Hidden')
    expect(html).not.toContain('<form')
  })

  it('searches both lesson languages, sorts tied lessons by stable number and paginates', () => {
    const cards = Array.from({ length: 30 }, (_, i) => ({
      id: i + 1,
      lesson: i + 1,
      title: 'Exercise ' + (i + 1),
      level: i % 2 ? 'Advanced' : 'Beginner',
      ar: { title: 'تمرين ' + (i + 1) },
    })).reverse()
    expect(filterLessons(cards, {}, 1).items[0].id).toBe(1)
    expect(filterLessons(cards, {}, 2).items).toHaveLength(5)
    expect(filterLessons(cards, { order: 'desc' }, 1).items[0].id).toBe(30)
    expect(filterLessons(cards, { q: 'تَمرِين ٢٦' }, 1).items[0].id).toBe(26)
    expect(filterLessons(cards, { q: 'تمرين 26' }, 1).items[0].id).toBe(26)
    expect(filterLessons(cards, { q: 'exercise', level: 'Advanced' }, 1).total).toBe(15)
    expect(cards[0].id).toBe(30)
  })

  it('keeps the original course and detection records unchanged while rendering Arabic', () => {
    const lesson = Object.freeze({
      id: 11,
      lesson: 11,
      title: 'Test',
      task: 'Task',
      ar: {
        title: 'اختبار',
        task: 'مهمة',
        guide: 'تلميح مستقل',
        success: 'سجّل المشاهدة',
        expected_results: 'نتيجة عربية',
        limitations: 'الحدود',
      },
    })
    const html = renderToStaticMarkup(
      <Locale.Provider value={ar}>
        <Exercise record={lesson} />
      </Locale.Provider>,
    )
    expect(html).toContain('نتيجة عربية')
    expect(html).toContain('سجّل المشاهدة')
    expect(html).not.toContain('Task')
    expect(lesson.task).toBe('Task')
    const alert = Object.freeze({
      id: 12,
      rule_id: 'CS-012',
      title: 'Account change after sign-in',
      reason: 'Change',
    })
    expect(displayRow(ar, alert).title).toBe('تعديل حساب بعد الدخول')
    expect(displayRow(en, alert).title).toBe(alert.title)
    const custom = { ...alert, rule_id: 'custom' }
    expect(displayRow(ar, custom)).toBe(custom)
    expect(
      reportSummary(ar, {
        id: 2,
        resource: 'alerts',
        target_id: 12,
        data: alert,
        summary: 'Change',
      }),
    ).toContain('تعديل للحساب')
    expect(alert.reason).toBe('Change')
  })

  it('explains both context limits without declaring skipped or legacy scans complete', () => {
    expect(renderToStaticMarkup(<Replay row={{ id: 1 }} />)).toBe('')
    const replay = {
      mode: 'rescan',
      limit: 25000,
      selected: 25000,
      truncated: true,
      expected_hosts_truncated: true,
    }
    const html = renderToStaticMarkup(
      <Locale.Provider value={ar}>
        <Replay row={{ id: 2, replay }} />
      </Locale.Provider>,
    )
    expect(html).toContain('25,000')
    expect(html).toContain('اقتُطع')
    expect(html).toContain('فاستُبعد بعضها')
  })

  it('localizes known validation and rule errors while retaining unknown diagnostics', () => {
    for (const message of [
      'Invalid credentials',
      'Use each username only once',
      'Only the case manager or an administrator can manage access',
      'Unsupported Sigma field or modifier: host|unknown',
      'Only a single supported equality test in brackets is accepted',
      'reason required',
      'Record unavailable',
      'Invalid time window',
      'YARA worker timed out',
    ]) {
      expect(importMessage(ar, message)).toMatch(/[ء-ي]/u)
      expect(importMessage(en, message)).toBe(message)
    }
    expect(importMessage(ar, 'Some user text')).toBe('Some user text')
  })
})
