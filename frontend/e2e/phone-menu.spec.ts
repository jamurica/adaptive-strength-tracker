import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { menuLink } from './menu'

const button = (page: Page) => page.getByRole('button', { name: /^Menu / })
const pages = (page: Page) => page.getByRole('navigation', { name: 'Main navigation' })

test('on a narrow screen the pages stand behind one button with the name of the present one', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'desktop', 'Narrow screens')
  await page.goto('/#/history')
  await expect(button(page)).toHaveAccessibleName('Menu History')
  await expect(button(page)).toHaveAttribute('aria-expanded', 'false')
  await expect(pages(page)).toBeHidden()
  // The page itself begins at once.
  const heading = page.getByRole('heading', { name: 'Training history', level: 1 })
  expect((await heading.boundingBox())!.y).toBeLessThan(140)

  await button(page).tap()
  await expect(button(page)).toHaveAttribute('aria-expanded', 'true')
  await expect(pages(page).getByRole('link')).toHaveCount(12)
  await expect(pages(page).getByRole('link', { name: 'History', exact: true })).toHaveAttribute('aria-current', 'page')
  await pages(page).getByRole('link', { name: 'Goals', exact: true }).tap()
  await expect(page.getByRole('heading', { name: 'Goals', level: 1 })).toBeVisible()
  await expect(pages(page)).toBeHidden()
  await expect(button(page)).toHaveAccessibleName('Menu Goals')
  await expect(page.getByRole('main')).toBeFocused()

  // The page that is open already closes the menu too, and so does a tap beside it.
  await (await menuLink(page, 'Goals')).tap()
  await expect(pages(page)).toBeHidden()
  await button(page).tap()
  await page.getByRole('heading', { name: 'Goals', level: 1 }).tap()
  await expect(pages(page)).toBeHidden()

  // The tap that closes it also does what it is for, although the page moves.
  await page.goto('/#/history')
  const calendar = page.getByRole('group', { name: 'History view' }).getByRole('button', { name: 'Calendar', exact: true })
  await expect(calendar).toBeVisible()
  await button(page).tap()
  await calendar.tap()
  await expect(calendar).toHaveAttribute('aria-pressed', 'true')
  await expect(pages(page)).toBeHidden()

  // Pages without an entry of their own have a name as well.
  await page.goto('/#/workouts/new')
  await expect(button(page)).toHaveAccessibleName('Menu Enter workout')
  for (const width of [320, 360, 412]) {
    await page.setViewportSize({ width, height: 740 })
    for (const route of ['#/body', '#/administration']) {
      await page.goto(`/${route}`)
      await button(page).click()
      await expect(pages(page)).toBeVisible()
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
      expect((await button(page).boundingBox())!.height).toBeGreaterThanOrEqual(44)
    }
  }
})

test('the menu of a narrow screen works from the keyboard', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'iphone', 'Safari goes to links from the keyboard only with a setting')
  await page.setViewportSize({ width: 600, height: 800 })
  await page.goto('/#/history')
  await button(page).focus()
  await page.keyboard.press('Enter')
  await expect(pages(page)).toBeVisible()
  await page.keyboard.press('Tab')
  await expect(pages(page).getByRole('link').first()).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(pages(page)).toBeHidden()
  await expect(button(page)).toBeFocused()
  await page.keyboard.press('Space')
  await page.keyboard.press('Tab')
  await page.keyboard.press('Enter')
  await expect(page.getByRole('heading', { name: 'Dashboard', level: 1 })).toBeVisible()
  await expect(pages(page)).toBeHidden()
  // The closed menu has no stops of the Tab key.
  await button(page).focus()
  await page.keyboard.press('Tab')
  expect(await page.evaluate(() => document.activeElement!.closest('.navigation'))).toBeNull()
})

test('a wide screen shows every page at once, without the button', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop', 'A wide screen')
  await page.goto('/#/history')
  await expect(pages(page).getByRole('link')).toHaveCount(12)
  await expect(pages(page)).toBeVisible()
  await expect(button(page)).toBeHidden()
  await pages(page).getByRole('link', { name: 'Goals', exact: true }).click()
  await expect(pages(page)).toBeVisible()
})
