import { createContext, useContext, useEffect, useState } from 'react'

export type Lang = (en: string, ar: string) => string
export const Locale = createContext<Lang>((en) => en)
export const useT = () => useContext(Locale)
export type Params = Record<string, string>
export type Row = Record<string, unknown> & { id: string | number }
export type Results = { items: Row[]; total: number }
export type User = { username: string; role: string; training: boolean }
export type Counts = Record<string, number>
export type ResponseTime = { samples: number; mean_minutes: number | null }
export type Overview = {
  window_end: string
  queue_before: string
  aged_active: number
  first_update: ResponseTime
  first_closure: ResponseTime
  indicators: number
  detections: { rule_id: string; title: string; hits: number }[]
  technique_names: Record<string, string>
  enabled_rules: number
  mapped_rules: number
  training: boolean
  total: number
  period: number
  open: number
  active: number
  closed: number
  assets: number
  mean_minutes: number | null
  sources: Counts
  severity: Counts
  top_rules: Counts
  techniques: string[]
  series: { time: string; events: number; alerts: number }[]
}
export const api = '/api/v1/'
export const number = (n: number) => n.toLocaleString('en-US', { maximumFractionDigits: 1 })
export const date = (d: unknown, day = true) =>
  new Date(String(d)).toLocaleString([], {
    ...(day ? { month: 'short', day: 'numeric' } : {}),
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  })
export const pretty = (k: string) => k.replaceAll('_', ' ').replace(/^./, (s) => s.toUpperCase())
export const query = (p: Params) =>
  new URLSearchParams(Object.entries(p).filter(([, v]) => !!v)).toString()
export const fmt = (v: unknown) =>
  v === undefined || v === null || v === ''
    ? '—'
    : typeof v === 'string' && /^\d{4}-\d\d-\d\dT\d\d:/.test(v)
      ? date(v)
      : Array.isArray(v)
        ? v
            .map((x: unknown) => (typeof x === 'object' ? JSON.stringify(x) : String(x)))
            .join(', ') || '—'
        : typeof v === 'object'
          ? JSON.stringify(v)
          : String(v)
export const severities = ['critical', 'high', 'medium', 'low', 'informational']
export const colors = ['#fd637b', '#f9a05e', '#f2d05e', '#54b0fe', '#8494ae']
export function severityName(t: Lang, v: string) {
  const i = severities.indexOf(v.toLowerCase())
  return i < 0 ? pretty(v) : t(pretty(v), ['حرجة', 'عالية', 'متوسطة', 'منخفضة', 'معلوماتية'][i])
}
export async function request<T = Row>(
  path: string,
  data?: unknown,
  method = data === undefined ? 'GET' : 'POST',
  signal?: AbortSignal,
): Promise<T> {
  const multipart = data instanceof FormData
  const res = await fetch(api + path, {
    method,
    signal,
    headers: multipart || data === undefined ? {} : { 'Content-Type': 'application/json' },
    body: multipart ? data : JSON.stringify(data),
  })
  const value = await res.json().catch(() => null)
  if (!res.ok) {
    if (res.status === 401 && path !== 'login') window.dispatchEvent(new Event('expired'))
    const detail = value?.detail ?? value?.error?.message ?? value?.error
    throw new Error(
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((x) => x.msg).join(', ')
          : res.statusText,
    )
  }
  return value
}
export function useData<T>(path: string, revision = 0) {
  const [data, setData] = useState<T>()
  const [error, fail] = useState('')
  useEffect(() => {
    const c = new AbortController()
    setData(undefined)
    fail('')
    if (path)
      request<T>(path, undefined, 'GET', c.signal)
        .then((value) => {
          if (!c.signal.aborted) setData(value)
        })
        .catch((e) => {
          if (!c.signal.aborted) fail(e.message)
        })
    return () => c.abort()
  }, [path, revision])
  return { data, error }
}
export function useDelay<T>(value: T, ms = 250) {
  const [out, set] = useState(value)
  useEffect(() => {
    const id = setTimeout(() => set(value), ms)
    return () => clearTimeout(id)
  }, [value, ms])
  return out
}
