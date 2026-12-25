import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { runLabel } from './isolation'

async function expectNoHorizontalOverflow(page: Page) {
  const viewport = page.viewportSize()
  expect(viewport).not.toBeNull()
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(viewport!.width)
}

test('quick entry previews notation and adds the sets only on request', async ({ page }, testInfo) => {
  const title = `Synthetic quick entry (${runLabel(testInfo)})`
  await page.goto('/#/workouts/new')
  await page.getByLabel('Workout name', { exact: true }).fill(title)
  await page.getByLabel('Search exercises', { exact: true }).fill('barbell bench')
  await page.getByRole('button', { name: 'Barbell Bench Press', exact: true }).click()

  const entry = page.getByRole('textbox', { name: 'Quick entry', exact: true })
  const add = page.getByRole('button', { name: 'Add sets', exact: true })
  const weights = page.getByRole('spinbutton', { name: 'Weight (kg)', exact: true })

  // An ambiguous count with an effort mark is reported and nothing can be added.
  await entry.fill('80x8(3)(!)')
  await expect(page.getByText('Nothing can be added: 1 problem to fix.', { exact: true })).toBeVisible()
  await expect(page.getByText(/A count with an effort mark is ambiguous/)).toBeVisible()
  await expect(add).toBeDisabled()
  await expect(weights).toHaveCount(0)

  // A valid entry shows its sets first; the editor still has none.
  await entry.fill('70, 75x9(!), 80x8.5(X)(belt)')
  await expect(page.getByText('3 sets ready to add.', { exact: true })).toBeVisible()
  const preview = page.getByRole('region', { name: 'Quick entry preview', exact: true })
  await expect(preview.getByRole('row')).toHaveCount(4)
  await expect(preview.getByRole('row').nth(3)).toContainText('80 kg')
  await expect(preview.getByRole('row').nth(3)).toContainText('8.5 reps; belt')
  await expect(weights).toHaveCount(0)
  await expectNoHorizontalOverflow(page)
  await page.getByRole('button', { name: 'Add 3 sets', exact: true }).click()
  await expect(weights).toHaveCount(3)
  await expect(entry).toHaveValue('')
  await expect(page.getByText('3 sets added. Save the workout to keep them.', { exact: true })).toBeVisible()

  // Ctrl+Enter adds as well, after the sets already there.
  await entry.fill('80x7')
  await expect(page.getByText('1 set ready to add.', { exact: true })).toBeVisible()
  await entry.press('Control+Enter')
  await expect(weights).toHaveCount(4)
  await expectNoHorizontalOverflow(page)

  await page.getByRole('button', { name: 'Save draft', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Training history' })).toBeVisible()
  await page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: title, exact: true }) })
    .getByRole('link', { name: 'Edit', exact: true }).click()

  await expect(weights).toHaveCount(4)
  const reps = page.getByRole('spinbutton', { name: 'Reps', exact: true })
  const rir = page.getByRole('spinbutton', { name: 'RIR', exact: true })
  for (const [index, [weight, repetitions, reserve]] of [['70', '9', ''], ['75', '9', '1'], ['80', '8', '0'], ['80', '7', '']].entries()) {
    await expect(weights.nth(index)).toHaveValue(weight)
    await expect(reps.nth(index)).toHaveValue(repetitions)
    await expect(rir.nth(index)).toHaveValue(reserve)
  }
  const third = page.getByRole('group', { name: 'Set 3', exact: true })
  // Filled details are in sight on every width, so there is nothing to open.
  await expect(third.getByRole('combobox', { name: 'Muscular failure', exact: true })).toHaveValue('true')
  await expect(third.getByRole('textbox', { name: 'Set notes', exact: true })).toHaveValue('8.5 reps; belt')
  await expect(third.getByRole('combobox', { name: 'Set status', exact: true })).toHaveValue('completed')
})
