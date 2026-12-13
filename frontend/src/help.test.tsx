import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { Help, journey, topics } from './help'
import { Locale } from './lib'
import { names } from './pages'
import { checks, Study } from './study'
import { Exports } from './views'

describe('Local guidance and report language', () => {
  it('prioritizes the current topic, searches terms in either language and covers each section', () => {
    const order = topics('rules', '')
    expect(order[0]).toBe('rules')
    expect(new Set(order)).toEqual(new Set(names))
    expect(topics('alerts', 'أدِلّة')).toContain('evidence')
    expect(topics('events', 'yArA')).toContain('files')
    expect(topics('events', 'الحوادث membership')).toContain('incidents')
    expect(topics('events', 'beyond-scope')).toEqual([])
    expect(journey).toContain('incidents')
    expect(journey.at(-1)).toBe('lab')
  })
  it('provides localized documentation and examples for every page', () => {
    const content = renderToStaticMarkup(
      <Locale.Provider value={(_, ar) => ar}>
        <Help page="overview" tour={false} close={() => {}} />
      </Locale.Provider>,
    )
    expect(content).toContain('USER-GUIDE.ar.md')
    expect(content).toContain('البحث في المساعدة')
    expect(content.match(/فتح القسم/g)).toHaveLength(names.length)
    expect(content).toContain('أعد الجولة')
    expect(content).toContain('host:auth-01')
  })
  it('keeps only unique lesson numbers and ignores broken browser data', () => {
    expect([...checks('[1,2,30,1,-4,0,31,1.2,"3",false,null]')]).toEqual([1, 2, 30])
    for (const raw of [null, '{', '{"1":true}', '3']) expect(checks(raw).size).toBe(0)
    expect(renderToStaticMarkup(<Study rows={[]} />)).toBe('')
    expect(renderToStaticMarkup(<Study rows={[{ id: 2, lesson: 4 }]} />)).toContain('0 / 1')
  })
  it('passes the display language to HTML exports without changing the other exports', () => {
    const html = renderToStaticMarkup(
      <Locale.Provider value={(_, ar) => ar}>
        <Exports k="reports" p={{ q: 'id:1' }} />
      </Locale.Provider>,
    )
    expect(html).toContain('format=html&amp;lang=ar')
    expect(html.match(/lang=ar/g)).toHaveLength(1)
    expect(html).toContain('q=id%3A1')
  })
})
