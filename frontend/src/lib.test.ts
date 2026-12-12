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
