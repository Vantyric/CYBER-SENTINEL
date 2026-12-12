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
    const [res] = await Promise.all([single(path), button(title).click()])
    expect(res.ok(), path + ' ' + res.status()).toBeTruthy()
    return res.json()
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
  const result = await submit('ingest', 'Import')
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
  await page.keyboard.press('Escape')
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
  await page.keyboard.press('Escape')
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
