import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'

const account = process.env.SENTINEL_TEST_ACCOUNT
test.skip(!account || process.env.SENTINEL_WRITE_LAB !== '1', 'Use an isolated synthetic lab')

test('First launch, replay, pinned dashboard filters and browser-only lesson checks', async ({
  page,
  browserName,
}) => {
  const cred = JSON.parse(readFileSync(account!, 'utf8'))
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const shot = async (name: string) => {
    if (browserName === 'chromium' && process.env.SENTINEL_SCREENSHOTS)
      await page.screenshot({
        path: process.env.SENTINEL_SCREENSHOTS + '/' + name + '.png',
        animations: 'disabled',
      })
  }
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/?lang=ar#overview')
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
  await expect(page).toHaveURL(/\/#overview$/)
  await page.locator('[name=username]').fill(cred.username)
  await page.locator('[name=password]').fill(cred.password)
  await button('تسجيل الدخول').click()
  await expect(page.locator('.metric')).toHaveCount(4)
  await button('ابدأ الجولة').press('Enter')
  await expect(page.getByRole('dialog')).toContainText('1 / 6')
  await button('الخطوة التالية').press('Enter')
  await expect(page.getByRole('dialog')).toContainText('2 / 6')
  await shot('tour-ar')
  await page.setViewportSize({ width: 360, height: 740 })
  const overflow = () =>
    page.locator('dialog').evaluate((dialog) => dialog.scrollWidth - dialog.clientWidth)
  expect(await overflow()).toBeLessThanOrEqual(1)
  await page.setViewportSize({ width: 1440, height: 1000 })
  await button('تخطَّ الجولة').click()
  await button('English').click()
  await page.reload()
  await expect(page.locator('.metric')).toHaveCount(4)
  await expect(button('Start tour')).toHaveCount(0)
  await button('Help center').click()
  await expect(page.locator('.help-center summary')).toHaveCount(14)
  await page.getByRole('searchbox', { name: 'Search help' }).fill('PCAPNG')
  await expect(page.locator('.help-center summary')).toHaveCount(1)
  await expect(page.locator('.help-center summary')).toContainText('Network analysis')
  await shot('help-en')
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze()
  expect(violations.map((v) => [v.id, v.nodes[0].target])).toEqual([])
  await page.setViewportSize({ width: 360, height: 740 })
  expect(await overflow()).toBeLessThanOrEqual(1)
  await page.setViewportSize({ width: 1440, height: 1000 })
  await button('Replay tour').click()
  for (let i = 0; i < 5; i++) await button('Next step').click()
  await button('Finish').click()
  const rule = page.locator('.bars:not(.sources) button').first()
  const id = (await rule.locator('span b').innerText()).split(' ')[0]
  const hits = await rule.locator(':scope > b').innerText()
  await rule.click()
  await expect(page.locator('.chips')).toContainText(id)
  await expect(page.locator('.chips')).toContainText('Since')
  await expect(page.locator('.chips')).toContainText('Until')
  await expect(page.locator('.breakdown strong')).toHaveText(hits)
  await page.locator('nav a[href="#lab"]').click()
  await page.locator('tbody button').first().click()
  await page.locator('.exercise summary').click()
  await page.locator('.study-check input').check()
  await page.keyboard.press('Escape')
  await page.reload()
  await expect(page.locator('.study-tracker strong')).toContainText('1 / 30')
  await page.locator('tbody button').first().click()
  await page.locator('.exercise summary').click()
  await page.locator('.study-check input').uncheck()
  await page.keyboard.press('Escape')
  await expect(page.locator('.study-tracker strong')).toContainText('0 / 30')
})
