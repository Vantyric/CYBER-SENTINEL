import { test, expect, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'

const account = process.env.SENTINEL_TEST_ACCOUNT
test.skip(
  !account || process.env.SENTINEL_WRITE_LAB !== '1',
  'Use only an isolated training workspace',
)
async function accessible(page: Page) {
  await page.evaluate(async () => {
    await document.fonts.ready
    const transitions = document.getAnimations().filter((a) => a instanceof CSSTransition)
    await Promise.allSettled(transitions.map((a) => a.finished))
  })
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze()
  expect
    .soft(violations.map((v) => [v.id, v.nodes[0].target, v.nodes[0].failureSummary]))
    .toEqual([])
}

test('Case access, receipt status and manual hold using English and Arabic', async ({
  page,
  browserName,
}) => {
  const cred = JSON.parse(readFileSync(account!, 'utf8'))
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const nav = async (name: string) => {
    await page.locator('nav a[href="#' + name + '"]').click()
  }
  await page.goto('/')
  await expect(page.getByLabel('Username')).toBeFocused()
  await page.keyboard.type(cred.username)
  await page.keyboard.press('Tab')
  await expect(page.getByLabel('Password')).toBeFocused()
  await page.getByLabel('Password').fill(cred.password)
  await page.keyboard.press('Enter')
  await expect(page.locator('.metric')).toHaveCount(4)
  await nav('incidents')
  await page.locator('tbody button').first().click()
  const grants = page.locator('.permissions summary')
  await grants.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByLabel('Case manager')).toBeVisible()
  await accessible(page)
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await nav('evidence')
  await page.locator('tbody button').first().click()
  await expect(page.locator('.assurance')).toContainText('Unsigned')
  await page
    .locator('.assurance input[type=file]')
    .setInputFiles({
      name: 'incomplete.json',
      mimeType: 'application/json',
      buffer: Buffer.from('{}'),
    })
  await expect(page.locator('.assurance')).toContainText('Failed')
  await accessible(page)
  await page.keyboard.press('Escape')
  await nav('settings')
  await button('Retention').click()
  await button('Preview files').click()
  await expect(page.locator('.assure-item').first()).toBeVisible()
  await button('Place hold').first().click()
  await expect(button('Release hold').first()).toBeVisible()
  await accessible(page)
  await button('العربية').click()
  await button('الوضع الفاتح').click()
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
  await expect(button('رفع الحجز').first()).toBeVisible()
  await expect(page.locator('.retention')).toContainText('حُدّث الحجز والمعاينة.')
  await page.setViewportSize({ width: 360, height: 800 })
  await page.evaluate(() => document.fonts.ready)
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth - innerWidth),
  ).toBeLessThanOrEqual(1)
  await accessible(page)
  if (browserName === 'chromium' && process.env.SENTINEL_SCREENSHOTS)
    await page.screenshot({
      path: process.env.SENTINEL_SCREENSHOTS + '/retention-ar.png',
      fullPage: true,
      animations: 'disabled',
    })
  await button('رفع الحجز').first().click()
  await expect(button('وضع حجز').first()).toBeVisible()
  await expect(button('رفع الحجز')).toHaveCount(0)
})

test('Light theme contrast, RTL export placement and clearing an alert assignment', async ({
  page,
}) => {
  // Keep transient theme colors out of the contrast measurement.
  await page.emulateMedia({ reducedMotion: 'reduce' })
  const cred = JSON.parse(readFileSync(account!, 'utf8'))
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  await page.goto('/')
  await page.getByLabel('Username').fill(cred.username)
  await page.getByLabel('Password').fill(cred.password)
  await button('Sign in').click()
  await page.locator('nav a[href="#alerts"]').click()
  await page.locator('tbody button').first().click()
  const drawer = page.locator('dialog.drawer')
  for (const value of ['Lab assignment', '']) {
    await button('Update').click()
    await page.locator('.editor [name=owner]').fill(value)
    const [response] = await Promise.all([
      page.waitForResponse((r) => r.request().method() === 'PATCH' && r.url().includes('/alerts/')),
      button('Confirm').click(),
    ])
    expect(response.ok()).toBeTruthy()
    expect((await response.json()).owner).toBe(value)
    await expect(drawer.locator('.save-notice')).toHaveText('Changes saved.')
    await expect(drawer.locator('dl').first()).toBeVisible()
  }
  await button('Update').click()
  await expect(page.locator('.editor [name=owner]')).toHaveValue('')
  await page.keyboard.press('Escape')
  await expect(page.locator('.editor')).toHaveCount(0)
  await page.keyboard.press('Escape')
  await page.locator('nav a[href="#incidents"]').click()
  await button('العربية').click()
  await button('الوضع الفاتح').click()
  await expect(page.locator('tbody button').first()).toBeVisible()
  await accessible(page)
  await page.setViewportSize({ width: 360, height: 800 })
  await page.locator('.export summary').press('Enter')
  const box = await page.locator('.export div').boundingBox()
  expect(box).not.toBeNull()
  expect(box!.x).toBeGreaterThanOrEqual(0)
  expect(box!.x + box!.width).toBeLessThanOrEqual(360)
})
