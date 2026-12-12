import {
  Activity,
  BellRing,
  ClipboardList,
  Crosshair,
  FileChartColumn,
  FileScan,
  Fingerprint,
  FlaskConical,
  Globe,
  LayoutDashboard,
  Monitor,
  Network,
  Settings,
  ShieldCheck,
} from 'lucide-react'
export const pages = {
  overview: [LayoutDashboard, 'Overview', 'نظرة عامة'],
  events: [Activity, 'Events', 'الأحداث'],
  alerts: [BellRing, 'Alerts', 'التنبيهات'],
  incidents: [ClipboardList, 'Incidents', 'الحوادث'],
  hunts: [Crosshair, 'Threat hunting', 'البحث عن التهديدات'],
  network: [Network, 'Network analysis', 'تحليل الشبكة'],
  indicators: [Globe, 'Threat intelligence', 'استخبارات التهديدات'],
  evidence: [Fingerprint, 'Digital forensics', 'الأدلة الرقمية'],
  files: [FileScan, 'File analysis', 'تحليل الملفات'],
  rules: [ShieldCheck, 'Detection rules', 'قواعد الكشف'],
  assets: [Monitor, 'Assets', 'الأصول'],
  reports: [FileChartColumn, 'Reports', 'التقارير'],
  lab: [FlaskConical, 'Training lab', 'مختبر التدريب'],
  settings: [Settings, 'Settings', 'الإعدادات'],
} as const
export type Page = keyof typeof pages
export const names = Object.keys(pages) as Page[]
export function go(page: Page, p: Record<string, string> = {}) {
  window.location.hash = page + (Object.keys(p).length ? '?' + new URLSearchParams(p) : '')
}
export function route() {
  const [name, q] = location.hash.slice(1).split('?')
  return {
    page: names.find((n) => name === n) ?? ('overview' as Page),
    params: Object.fromEntries(new URLSearchParams(q)),
  }
}
