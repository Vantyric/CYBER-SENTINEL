import { test, expect, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { names } from '../src/pages'
const cred = process.env.SENTINEL_TEST_ACCOUNT
test.skip(!cred, 'Set SENTINEL_TEST_ACCOUNT to the test lab account JSON path')
async function signIn(page: Page) {
  const { username, password } = JSON.parse(readFileSync(cred!, 'utf8'))
  const start = Date.now()
  await page.goto('/')
  await page.locator('[name=username]').fill(username)
  await page.locator('[name=password]').fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.locator('.metric')).toHaveCount(4)
  await expect(page.locator('.lab')).toHaveText('Synthetic lab')
  await expect(page.locator('tbody tr').first()).toBeVisible()
  console.log('Browser start to populated dashboard (ms)', Date.now() - start)
}
const fit = async (page: Page) => {
  await page.evaluate(() => document.fonts.ready)
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth - innerWidth),
  ).toBeLessThanOrEqual(1)
}
const capture = async (page: Page, name: string) => {
  if (process.env.SENTINEL_SCREENSHOTS)
    await page.screenshot({
      path: process.env.SENTINEL_SCREENSHOTS + '/' + name + '.png',
      fullPage: true,
      animations: 'disabled',
    })
}
async function submitLog(page: Page, name = 'Import') {
  const [accepted, finished] = await Promise.all([
    page.waitForResponse(
      (response) => response.url().includes('/api/v1/ingest/jobs?') && response.request().method() === 'POST',
    ),
    page.waitForResponse(async (response) => {
      if (!/\/api\/v1\/ingest\/jobs\/\d+$/.test(response.url()) || response.request().method() !== 'GET') return false
      const value = await response.json()
      return ['completed', 'partial', 'failed', 'cancelled'].includes(value.status)
    }),
    page.getByRole('button', { name, exact: true }).click(),
  ])
  expect(accepted.status()).toBe(202)
  const receipt = await accepted.json(), result = await finished.json()
  expect(result.attempt_id).toBe(receipt.attempt_id)
  return result
}
test('Dashboard, drill-down, command search and RTL', async ({ page, browserName }) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await signIn(page)
  for (const width of [360, 390, 768, 1024, 1280, 1440, 1920]) {
    await page.setViewportSize({ width, height: width < 600 ? 844 : 1000 })
    await fit(page)
    if (browserName === 'chromium' && [390, 1440].includes(width))
      await capture(page, width === 390 ? 'mobile' : 'overview')
  }
  await page.getByRole('button', { name: 'Analyze activity · Experimental' }).click()
  await expect(page.getByRole('dialog')).toContainText('Threshold')
  await page.keyboard.press('Escape')
  await page.locator('.metric').nth(1).click()
  await expect(page.locator('.chips')).toContainText('open')
  await page.locator('tbody button').first().click()
  await expect(page.getByRole('dialog')).toContainText('Event IDs')
  await page.keyboard.press('Escape')
  await page.keyboard.press('Control+k')
  await page.getByRole('dialog').getByRole('searchbox').fill('Overview')
  await page.getByRole('dialog').getByRole('button', { name: 'Overview' }).click()
  await page.getByRole('button', { name: 'العربية' }).click()
  await page.getByRole('button', { name: 'الوضع الفاتح' }).click()
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
  await page.setViewportSize({ width: 1280, height: 960 })
  await expect(page.locator('tbody tr').first()).toBeVisible()
  await fit(page)
  if (browserName === 'chromium') await capture(page, 'arabic-light')
  await page.setViewportSize({ width: 360, height: 800 })
  await fit(page)
  await page.locator('.menu:visible').first().click()
  await page.locator('nav a[href="#events"]').click()
  await expect(page.locator('tbody tr').first()).toBeVisible()
  await fit(page)
  expect(errors).toEqual([])
})
test('Workspace views, dialogs and accessibility', async ({ page, browserName }) => {
  await signIn(page)
  for (const name of names) {
    await page.locator('nav a[href="#' + name + '"]').click()
    if (name === 'settings') await page.getByRole('button', { name: 'Accounts' }).click()
    await expect(page.locator('tbody tr').first()).toBeVisible()
    await fit(page)
    if (browserName === 'chromium' && name !== 'overview') await capture(page, name)
    const { violations } = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
      .analyze()
    console.log(
      name,
      'axe findings:',
      violations.map((v) => v.id + ' ' + v.nodes[0].target.join(' ')).join(', ') || 'none',
    )
    expect
      .soft(
        violations.map((v) => v.id),
        name,
      )
      .toEqual([])
    if (name !== 'overview') {
      if (name === 'incidents')
        await page.getByRole('button', { name: 'Sign-in sequence on auth-01' }).first().click()
      else await page.locator('tbody button').first().click()
      await expect(page.getByRole('dialog').locator('dl')).toBeVisible()
      if (
        browserName === 'chromium' &&
        ['network', 'incidents', 'lab', 'evidence', 'files'].includes(name)
      )
        await capture(page, name + '-detail')
      await page.keyboard.press('Escape')
    }
    await page.setViewportSize({ width: 360, height: 844 })
    await fit(page)
    await page.setViewportSize({ width: 1440, height: 1000 })
  }
})

test('Synthetic log → alert → case → evidence → report', async ({ page, browserName }) => {
  test.skip(process.env.SENTINEL_WRITE_LAB !== '1', 'Enable writes only on a disposable lab')
  await signIn(page)
  const host = 'lab-' + browserName + '-' + Date.now()
  const name = 'Policy review · ' + host
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const nav = (k: string) => page.locator('nav a[href="#' + k + '"]').click()
  const single = (path: string) =>
    page.waitForResponse(
      (r) => r.url().includes('/api/v1/' + path) && r.request().method() === 'POST',
    )
  const submit = async (path: string, title = 'Confirm') => {
    const editor = page.locator('dialog[open]:not(.drawer)')
    await expect(editor).toHaveCount(1)
    const [res] = await Promise.all([single(path), button(title).click()])
    expect(res.ok(), path + ' ' + res.status()).toBeTruthy()
    const data = await res.json()
    // Receiving JSON can precede React closing the busy editor. Escape belongs
    // to the underlying drawer only once submission has finished in the UI.
    if (path === 'rules/preview') {
      await expect(editor).toBeVisible()
    } else {
      await expect(editor).toHaveCount(0)
    }
    return data
  }
  const closeSavedRecord = async () => {
    const drawer = page.locator('dialog.drawer[open]')
    await expect(drawer.locator('.save-notice')).toHaveText('Changes saved.')
    await expect(drawer.locator('dl').first()).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByRole('dialog')).toHaveCount(0)
  }
  await button('Import logs').click()
  const content = {
    host,
    event_type: 'security_change',
    message: 'Synthetic policy change',
    timestamp: new Date().toISOString(),
  }
  await page.locator('[type=file]').setInputFiles({
    name: 'policy.json',
    mimeType: 'application/json',
    buffer: Buffer.from(JSON.stringify([content])),
  })
  await page.locator('[name=format]').selectOption('json')
  const result = await submitLog(page)
  expect(result.accepted).toBe(1)
  expect(result.alerts).toBeGreaterThanOrEqual(1)
  await button('Close').click()
  await nav('alerts')
  await page.getByRole('searchbox').fill(host)
  await page.locator('tr').filter({ hasText: host }).first().getByRole('button').click()
  await button('Create incident').click()
  await page.locator('[name=title]').fill(name)
  const incident = await submit('incidents')
  expect(incident.alert_ids).toHaveLength(1)
  expect(incident.event_ids.length).toBeGreaterThan(0)
  await closeSavedRecord()
  await nav('incidents')
  await button(name).first().click()
  await page.getByLabel('Zoom from latest entry').selectOption('5')
  await expect(page.locator('.investigation')).toContainText('created')
  await button('Add evidence').click()
  await page.locator('[type=file]').setInputFiles({
    name: 'receipt.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('Authorized synthetic policy receipt'),
  })
  await page.locator('[name=source]').fill('Test lab')
  const receipt = await submit('evidence', 'Import')
  expect(receipt.incident_id).toBe(incident.id)
  await button('Report').click()
  const report = await submit('reports')
  expect(report.data.evidence[0].sha256).toEqual(receipt.sha256)
  await closeSavedRecord()
  await nav('reports')
  await button(name).first().click()
  await expect(page.getByRole('dialog')).toContainText(receipt.sha256)
  await page.keyboard.press('Escape')
  await nav('settings')
  await button('Configuration reviews').click()
  await button('Create').click()
  await page.locator('[name=source]').fill('Reported lab settings')
  await page.locator('[name=firewall]').selectOption('enabled')
  await page.locator('[name=updates]').selectOption('pending')
  const review = await submit('reviews')
  expect(review.results.map((r: { priority: string }) => r.priority)).toEqual([
    'informational',
    'high',
  ])
  await nav('hunts')
  await button('Authentication failures').click()
  await button('Run hunt').click()
  await expect(page.locator('tbody tr').first()).toContainText('login_failed')
  await nav('rules')
  await button('Import rule').click()
  await page.locator('[name=kind]').selectOption('yara')
  await page
    .locator('[name=definition]')
    .fill('rule LabMarker { strings: $a = "SENTINEL_TEST" condition: $a }')
  await page.locator('[name=source]').fill('Cyber Sentinel synthetic fixture')
  await page.locator('[name=license]').fill('MIT')
  const preview = await submit('rules/preview', 'Preview')
  expect(preview.synthetic_matches).toBe(1)
})

test('Teaching, import recovery, custody export and reviewed hunt results', async ({
  page,
  browserName,
}) => {
  test.skip(process.env.SENTINEL_WRITE_LAB !== '1', 'Use a disposable synthetic lab')
  await signIn(page)
  const btn = (name: string) => page.getByRole('button', { name, exact: true })
  const nav = (route: string) => page.locator('nav a[href="#' + route + '"]').click()
  const close = () => page.keyboard.press('Escape')
  await btn('Learning mode').click()
  await expect(page.locator('.lesson')).toContainText('Read the time window')
  await nav('events')
  await expect(page.locator('.lesson')).toContainText('From input to observation')
  await btn('Import logs').click()
  await page.locator('input[type=file]').setInputFiles({
    name: 'example.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from(
      '2026-12-11T09:00:00Z test-' +
        browserName +
        ' sshd[1]: Failed password for trainee from 192.0.2.9 port 40001 ssh2',
    ),
  })
  await page.locator('[name=format]').selectOption('evtx')
  const attempt = (name: string) => submitLog(page, name)
  const bad = await attempt('Import')
  expect(bad.attempt_id).toBeTruthy()
  expect(bad.status).toBe('failed')
  await expect(page.getByRole('dialog').getByRole('alert')).toContainText('Import failed')
  await page.locator('[name=format]').selectOption('ssh')
  const good = await attempt('Retry import')
  expect(good.status).toBe('completed')
  await close()
  if (process.env.SENTINEL_EVTX_SAMPLE) {
    await btn('Import logs').click()
    await page.locator('input[type=file]').setInputFiles(process.env.SENTINEL_EVTX_SAMPLE)
    await page.locator('[name=format]').selectOption('evtx')
    const parsed = await attempt('Import')
    expect(parsed.accepted + parsed.duplicates).toBeGreaterThan(0)
    await close()
  }
  // Reattach to a real server job using the persisted ID, independently of the mocked outage test.
  await page.reload()
  await nav('settings')
  await btn('Import history').press('Enter')
  await expect(page.locator('tbody')).toContainText('failed')
  await expect(page.locator('tbody')).toContainText('completed')
  await page.locator('tbody').getByRole('button', { name: String(good.attempt_id), exact: true }).press('Enter')
  const follow = btn('Follow import')
  await expect(follow).toBeVisible()
  await follow.focus()
  await expect(follow).toBeFocused()
  const [resumed] = await Promise.all([
    page.waitForResponse((r) => r.url().endsWith('/api/v1/ingest/jobs/' + good.attempt_id)),
    page.keyboard.press('Space'),
  ])
  expect(await resumed.json()).toMatchObject({
    attempt_id: good.attempt_id,
    retry_of: bad.attempt_id,
    status: 'completed',
  })
  const dialog = page.getByRole('dialog', { name: 'Import status', exact: true })
  await expect(dialog.locator('dl')).toContainText('completed')
  await expect(dialog.getByRole('status')).toHaveText('Import complete.')
  await close()
  await expect(dialog).not.toBeVisible()
  await close()
  await btn('العربية').click()
  await page.locator('tbody').getByRole('button', { name: String(bad.attempt_id), exact: true }).press('Enter')
  const failed = page.getByRole('dialog')
  await expect(failed.locator('dl')).toContainText('تحقّق من الملف المحفوظ')
  await failed.locator('summary').filter({ hasText: 'JSON' }).press('Enter')
  await expect(failed.locator('details pre')).toContainText(bad.error)
  await close()
  await btn('English').click()
  await nav('evidence')
  await page.locator('tbody button').first().click()
  const receipt = page.getByRole('link', { name: 'Export custody manifest' })
  const file = await page.request.get((await receipt.getAttribute('href'))!)
  expect((await file.json()).checksum_sha256).toMatch(/^[a-f0-9]{64}$/)
  await close()
  await nav('network')
  await page.locator('tbody button').first().click()
  await expect(page.getByRole('dialog')).toContainText('Reassembled TCP streams')
  await page.locator('.topology button').first().click()
  await expect(page.locator('dialog .chips')).toBeVisible()
  await close()
  await nav('lab')
  await page.locator('tbody button').first().click()
  await page.locator('.exercise summary').click()
  await expect(page.locator('.exercise')).toContainText('Sample report')
  await close()
  await nav('incidents')
  await btn('Sign-in sequence on auth-01').first().click()
  const task = page.locator('.brief input[type=checkbox]').first()
  const checked = await task.isChecked()
  const [patch] = await Promise.all([
    page.waitForResponse(
      (r) => r.url().includes('/incidents/') && r.request().method() === 'PATCH',
    ),
    task.click(),
  ])
  expect(patch.ok()).toBeTruthy()
  await expect(task).toBeChecked({ checked: !checked })
  await close()
  await nav('hunts')
  await btn('Authentication failures').click()
  await btn('Run hunt').click()
  await expect(page.locator('tbody tr').first()).toContainText('login_failed')
  const id = await page.locator('tbody tr').first().locator('td').nth(1).innerText()
  await btn('Promote to case').click()
  await page.locator('input[name=event_ids]').fill(id)
  const [created] = await Promise.all([
    page.waitForResponse((r) => r.url().endsWith('/promote')),
    btn('Confirm').click(),
  ])
  expect((await created.json()).event_ids).toEqual([Number(id)])
})

test('Mocked API · import monitor survives page reload, explains outages and requests cancellation', async ({ page }) => {
  await signIn(page)
  const { username } = JSON.parse(readFileSync(cred!, 'utf8'))
  const id = 700041
  let lost = false
  let cancelled = false
  let cancellations = 0
  const state = (status = cancelled ? 'cancelled' : 'running') => ({
    id,
    attempt_id: id,
    actor: username,
    format: 'json',
    background: true,
    status,
    stage: status === 'running' ? 'storing' : status,
    percent: status === 'running' ? 65 : 100,
    processed: 3,
    total: 10,
    created_at: new Date().toISOString(),
  })
  // Controlled API responses verify the browser lifecycle; server cancellation is tested separately.
  await page.route('**/api/v1/ingest/jobs**', async (route) => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/cancel')) {
      cancellations += 1
      cancelled = true
      return route.fulfill({ status: 202, json: { ...state('cancelling'), cancel_requested: true } })
    }
    if (route.request().method() === 'POST') return route.fulfill({ status: 202, json: state('queued') })
    if (lost) return route.abort('failed')
    return route.fulfill({ json: state() })
  })
  await page.route('**/api/v1/attempts**', async (route) => {
    const path = new URL(route.request().url()).pathname
    return route.fulfill({ json: path.endsWith('/' + id) ? state() : { items: [state()], total: 1 } })
  })
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  await button('Import logs').click()
  await page.locator('input[type=file]').setInputFiles({
    name: 'synthetic.json',
    mimeType: 'application/json',
    buffer: Buffer.from('[{"host":"lab-reconnect"}]'),
  })
  await page.locator('[name=format]').selectOption('json')
  await button('Import').click()
  await expect(page.getByRole('dialog')).toContainText('Saving')
  await expect(page.getByRole('dialog').locator('progress')).not.toHaveAttribute('value')
  await button('Continue in background').press('Enter')
  expect(cancellations).toBe(0)
  await page.reload()
  await page.locator('nav a[href="#settings"]').click()
  await button('Import history').click()
  await button(String(id)).click()
  await button('Follow import').click()
  let monitor = page.getByRole('dialog', { name: 'Import status', exact: true })
  await expect(monitor).toContainText('Saving')
  lost = true
  await expect(monitor.getByRole('alert')).toContainText('Connection lost')
  await expect(monitor).toContainText('last known state')
  lost = false
  await expect(monitor.getByRole('alert')).toHaveCount(0)
  await button('Continue in background').click()
  await page.keyboard.press('Escape')
  await button('العربية').click()
  await button(String(id)).click()
  await button('متابعة الاستيراد').click()
  monitor = page.getByRole('dialog', { name: 'حالة الاستيراد', exact: true })
  await expect(monitor).toContainText('حفظ البيانات')
  await button('إلغاء الاستيراد').press('Space')
  await expect(monitor).toContainText('أُلغي الاستيراد. لم تُحفظ سجلات هذه المحاولة.')
  expect(cancellations).toBe(1)
  await expect(monitor.getByRole('button', { name: 'إعادة المحاولة', exact: true })).toBeEnabled()
})
