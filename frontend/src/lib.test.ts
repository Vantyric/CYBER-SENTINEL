import { describe, it, expect } from 'vitest'
import { query, fmt, severityName } from './lib'
describe('Browser formatting', () => {
  it('encodes structured filters without altering free text', () => {
    const p = { q: 'host:a&b Σ', source: '', status: 'New' }
    expect(Object.fromEntries(new URLSearchParams(query(p)))).toEqual({ q: p.q, status: p.status })
  })
  it('distinguishes empty fields from zero and false', () => {
    expect([undefined, null, '', 0, false].map(fmt)).toEqual(['—', '—', '—', '0', 'false'])
  })
  it('localizes severity and preserves unknown keys', () => {
    expect(severityName((_, ar) => ar, 'critical')).toBe('حرجة')
    expect(severityName((en) => en, 'unknown')).toBe('Unknown')
  })
})

import { distribution } from './context'
import { lessons, localValue } from './learn'
import { names } from './pages'
describe('Teaching and page breakdowns', () => {
  it('provides a bilingual guide for each area', () => {
    expect(Object.keys(lessons).sort()).toEqual([...names].sort())
    for (const page of names) expect(lessons[page][3].length).toBeGreaterThan(30)
  })
  it('orders page groups by count without interpreting object keys', () => {
    expect(
      distribution(
        [
          { id: 1, x: '__proto__' },
          { id: 2, x: 'ssh' },
          { id: 3, x: 'ssh' },
        ],
        'x',
      ),
    ).toEqual([
      ['ssh', 2],
      ['__proto__', 1],
    ])
  })
  it('localizes status values without rewriting user input', () => {
    expect(localValue((_, ar) => ar, 'status', 'Resolved')).toBe('تمت المعالجة')
    expect(localValue((_, ar) => ar, 'title', 'Resolved')).toBe('Resolved')
  })
})
