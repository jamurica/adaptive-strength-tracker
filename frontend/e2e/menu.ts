import type { Locator, Page } from '@playwright/test'

/** A page in the main navigation. On a narrow screen the pages stand behind one button, which this opens. */
export async function menuLink(page: Page, name: string): Promise<Locator> {
  const button = page.locator('.navigation-toggle')
  await page.locator('.sidebar').waitFor()
  if (await button.isVisible() && await button.getAttribute('aria-expanded') === 'false') await button.click()
  return page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name, exact: true })
}
