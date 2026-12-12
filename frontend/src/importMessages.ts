import { diagnostic } from './messages'
import { localValue } from './learn'
import { fmt, type Lang } from './lib'

// Match only known server diagnostics. A free-text observation or the raw JSON is never translated.
const messages: Record<string, string> = {
  'No valid records. Check format and retry.':
    'لم يُعثر على سجلات صالحة. تحقّق من الصيغة وأعد المحاولة.',
  'Import failed. Check the saved file, format, permissions and storage, then retry.':
    'فشل الاستيراد. تحقّق من الملف المحفوظ وصيغته والصلاحيات ومساحة التخزين، ثم أعد المحاولة.',
  'Import cancelled. No records from this job were committed.':
    'أُلغي الاستيراد. لم تُحفظ سجلات هذه المهمة.',
  'Saved input unavailable, changed or restart limit reached. Re-submit the original file.':
    'قد يكون الملف المحفوظ غير متاح أو تغيّر محتواه أو بلغ عدد مرات إعادة التشغيل الحد المسموح. أعد إرسال الملف الأصلي.',
  'Import worker was interrupted. Re-submit the original file.':
    'توقفت معالجة الاستيراد. أعد إرسال الملف الأصلي.',
  'Interrupted before commit. Re-submit the same file.':
    'توقفت المعالجة قبل تثبيت التغييرات. أعد إرسال الملف نفسه.',
  'Import rejected. Check file integrity, format and limits.':
    'رُفض الاستيراد. تحقّق من سلامة الملف وصيغته والحدود المسموح بها.',
  'Storage unavailable. Check import history before retry.':
    'التخزين غير متاح. راجع سجل الاستيراد قبل إعادة المحاولة.',
  'Choose a supported format and a nonempty file up to 10 MiB':
    'اختر صيغة مدعومة وملفًا غير فارغ لا يتجاوز 10 MiB.',
  'Import queue full. Finish or cancel a pending job':
    'قائمة الاستيراد ممتلئة. انتظر اكتمال مهمة أو ألغِ إحدى المهام المعلّقة.',
  'Saved import quota reached': 'بلغت ملفات الاستيراد المحفوظة الحد المسموح.',
  'Original attempt unavailable': 'محاولة الاستيراد الأصلية غير متاحة.',
  'Retry requires identical bytes and a failed, partial or cancelled attempt':
    'تتطلب إعادة المحاولة الملف نفسه دون أي تغيير، ومحاولة سابقة فاشلة أو جزئية أو ملغاة.',
  'Import token already used': 'استُخدم رمز الاستيراد هذا من قبل.',
  'Saved import token already used': 'استُخدم رمز الاستيراد المحفوظ هذا من قبل.',
  'Check request fields': 'تحقّق من حقول الطلب.',
  'Invalid request length': 'حجم الطلب غير صالح.',
  'Invalid input': 'المدخلات غير صالحة.',
  'Missing or malformed field': 'أحد الحقول مفقود أو صيغته غير صالحة.',
  'Conflicting record': 'يتعارض السجل مع سجل موجود.',
  'Empty log': 'ملف السجل فارغ.',
  'Invalid JSON array': 'مصفوفة JSON غير صالحة.',
  'No records': 'لا توجد سجلات.',
}

export function importMessage(t: Lang, message: string): string {
  if (Object.hasOwn(messages, message)) return t(message, messages[message])
  const line = /^Line ([1-9][0-9]*): invalid syntax, fields or size$/.exec(message)
  if (line) return t(message, `السطر ${line[1]} فيه خطأ في الصياغة أو الحقول أو الحجم.`)
  const record = /^Record ([1-9][0-9]*): invalid fields or size$/.exec(message)
  if (record) return t(message, `السجل ${record[1]} فيه خطأ في الحقول أو الحجم.`)
  return diagnostic(t, message)
}

export function importValue(t: Lang, key: string, value: unknown) {
  if (key === 'error' && typeof value === 'string') return importMessage(t, value)
  if (key === 'errors' && Array.isArray(value) && value.length)
    return value
      .map((v) => (typeof v === 'string' ? importMessage(t, v) : fmt(v)))
      .join(t(', ', ' · '))
  if (['background', 'interrupted', 'cancel_requested'].includes(key) && typeof value === 'boolean')
    return value ? t('Yes', 'نعم') : t('No', 'لا')
  return localValue(t, key, fmt(value))
}
