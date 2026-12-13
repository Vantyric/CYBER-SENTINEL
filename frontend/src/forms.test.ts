import { describe, expect, it } from 'vitest'
import { formData } from './forms'

const cleared = (...keys: string[]) => {
  const form = new FormData()
  for (const key of keys) form.set(key, '')
  return form
}

describe('Clearing values in the editor', () => {
  it('removes assignment labels without detaching evidence, events or alerts', () => {
    expect(
      formData(cleared('owner', 'incident_id', 'note'), 'alerts', {
        id: 1,
        owner: 'reviewer',
        incident_id: 8,
      }),
    ).toEqual({ owner: '' })
    const form = cleared(
      'description',
      'owner',
      'tasks',
      'actions',
      'lessons',
      'event_ids',
      'alert_ids',
      'decision',
    )
    expect(
      formData(form, 'incidents', {
        id: 8,
        description: 'old',
        owner: 'reviewer',
        tasks: ['check'],
        actions: 'draft',
        lessons: 'draft',
        event_ids: [1],
        alert_ids: [2],
        evidence_ids: [3],
      }),
    ).toEqual({ description: '', owner: '', tasks: [], actions: '', lessons: '' })
  })
  it('clears the last tag, expiry and notes and preserves an explicit zero confidence', () => {
    const form = cleared('tags', 'expires_at', 'notes')
    form.set('confidence', '0')
    expect(
      formData(form, 'indicators', {
        id: 1,
        tags: ['tag'],
        expires_at: '2026-02-01T01:00:00Z',
        notes: 'old',
        confidence: 60,
      }),
    ).toEqual({ tags: [], expires_at: null, notes: '', confidence: 0 })
  })
  it('resets saved hunt criteria and annotations without clearing unsubmitted values', () => {
    const form = cleared('q', 'host', 'since', 'until', 'hours', 'notes', 'outcome')
    expect(
      formData(form, 'hunts', {
        id: 1,
        q: 'e',
        host: 'lab',
        since: '2026-02-01',
        until: '2026-02-02',
        hours: 6,
        notes: 'old',
        outcome: 'draft',
        severity: 'high',
      }),
    ).toEqual({ q: '', host: '', since: '', until: '', hours: 0, notes: '', outcome: '' })
  })
  it('sends an empty list for cleared asset sources and omits blank defaults on creation', () => {
    const form = cleared('os', 'address', 'environment', 'owner', 'type', 'sources')
    form.set('expected', 'false')
    expect(formData(form, 'assets')).toEqual({ expected: false })
    expect(
      formData(form, 'assets', {
        id: 1,
        os: 'test',
        address: '192.0.2.1',
        environment: 'lab',
        owner: 'team',
        type: 'test',
        sources: ['manual'],
      }),
    ).toEqual({
      os: '',
      address: '',
      environment: '',
      owner: '',
      type: '',
      sources: [],
      expected: false,
    })
    form.set('sources', 'a, b')
    expect(formData(form, 'assets', { id: 2 })).toEqual({ expected: false, sources: ['a', 'b'] })
  })
})
