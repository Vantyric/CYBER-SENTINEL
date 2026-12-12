import { describe, expect, it } from 'vitest'
import { importMessage, importValue } from './importMessages'
import type { Lang } from './lib'

const en: Lang = (english) => english
const ar: Lang = (_, arabic) => arabic
const failed = 'No valid records. Check format and retry.'

describe('Import diagnostics', () => {
  it('keeps the original response available and localizes only the diagnostic field', () => {
    expect(importValue(en, 'error', failed)).toBe(failed)
    expect(importValue(ar, 'error', failed)).toBe('لم يُعثر على سجلات صالحة. تحقّق من الصيغة وأعد المحاولة.')
    expect(importValue(ar, 'message', failed)).toBe(failed)
    expect(importValue(ar, 'actor', 'failed')).toBe('failed')
  })

  it('explains retry requirements including cancelled attempts', () => {
    const conflict = 'Retry requires identical bytes and a failed, partial or cancelled attempt'
    expect(importMessage(en, conflict)).toBe(conflict)
    expect(importMessage(ar, conflict)).toContain('الملف نفسه دون أي تغيير')
    expect(importMessage(ar, conflict)).toContain('ملغاة')
  })

  it('preserves line and record numbers, ordering, and unknown messages in a frozen list', () => {
    const errors = Object.freeze([
      'Line 20: invalid syntax, fields or size',
      'Record 3: invalid fields or size',
      'Unknown diagnostic',
    ])
    expect(importValue(ar, 'errors', errors)).toBe(
      'السطر 20 فيه خطأ في الصياغة أو الحقول أو الحجم. · السجل 3 فيه خطأ في الحقول أو الحجم. · Unknown diagnostic',
    )
    expect(importValue(en, 'errors', errors)).toBe(errors.join(', '))
    expect(importValue(ar, 'errors', [])).toBe('—')
  })

  it('leaves unrecognized text untouched even with a familiar prefix or inherited property', () => {
    for (const text of ['Record 2: invalid fields or size (other)', 'constructor', '__proto__'])
      expect(importMessage(ar, text)).toBe(text)
  })

  it('renders job flags in the active language while leaving user strings intact', () => {
    expect(importValue(ar, 'background', true)).toBe('نعم')
    expect(importValue(en, 'interrupted', false)).toBe('No')
    expect(importValue(ar, 'actor', 'true')).toBe('true')
    expect(importValue(ar, 'status', 'failed')).toBe('فشل')
  })
})
