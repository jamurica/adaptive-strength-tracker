import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { runLabel } from './isolation'

async function expectNoHorizontalOverflow(page: Page) {
  const viewport = page.viewportSize()
  expect(viewport).not.toBeNull()
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(viewport!.width)
}

function historyEntry(page: Page, title: string) {
  return page.getByRole('listitem').filter({
    has: page.getByRole('heading', { name: title, exact: true }),
  })
}

test('logs, edits, copies and transfers a synthetic workout', async ({ page }, testInfo) => {
  const suffix = runLabel(testInfo)
  const title = `Synthetic bench session (${suffix})`
  const equipmentName = `Synthetic barbell (${suffix})`
  const copyTitle = `Synthetic follow-up session (${suffix})`
  const benchName = 'Barbell Bench Press'
  const discomfortNote = `${benchName}: discomfort 2/5`
  const historyHeading = page.getByRole('heading', { name: 'Training history' })

  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Training activity' })).toBeVisible()
  await expectNoHorizontalOverflow(page)
  await page.getByRole('link', { name: 'Equipment', exact: true }).click()
  await page.getByRole('button', { name: 'Add equipment', exact: true }).click()
  await page.getByLabel('Name', { exact: true }).fill(equipmentName)
  await page.getByRole('combobox', { name: 'Equipment type', exact: true }).selectOption('barbell')
  await page.getByRole('combobox', { name: 'Loading convention', exact: true }).selectOption('total')
  await page.getByRole('button', { name: 'Save equipment', exact: true }).click()
  await expect(page.getByText(equipmentName, { exact: true })).toBeVisible()

  await page.getByRole('link', { name: 'Dashboard', exact: true }).click()
  await page.getByRole('link', { name: 'Enter workout', exact: true }).click()
  await page.getByLabel('Workout name', { exact: true }).fill(title)
  await page.getByLabel('Search exercises', { exact: true }).fill('barbell bench')
  await page.getByRole('button', { name: benchName, exact: true }).click()
  await page.getByRole('combobox', { name: 'Equipment', exact: true }).selectOption({ label: equipmentName })
  await page.getByRole('button', { name: 'Add set', exact: true }).click()
  await page.getByRole('spinbutton', { name: 'Weight (kg)', exact: true }).fill('60')
  await page.getByRole('spinbutton', { name: 'Reps', exact: true }).fill('8')
  await expect(page.getByRole('spinbutton', { name: 'RIR', exact: true })).toHaveValue('')
  await expectNoHorizontalOverflow(page)
  await page.getByRole('button', { name: 'Save draft', exact: true }).click()
  await expect(historyHeading).toBeVisible()

  await page.reload()
  await historyEntry(page, title).getByRole('link', { name: 'Edit', exact: true }).click()
  await expect(page.getByRole('spinbutton', { name: 'Weight (kg)', exact: true })).toHaveValue('60')
  const reps = page.getByRole('spinbutton', { name: 'Reps', exact: true })
  await expect(reps).toHaveValue('8')
  await reps.fill('9')
  const rir = page.getByRole('spinbutton', { name: 'RIR', exact: true })
  const discomfort = page.getByRole('spinbutton', { name: 'Exercise discomfort (0–5)', exact: true })
  await expect(discomfort).toHaveValue('')
  await rir.fill('2.5')
  await discomfort.fill('2')
  await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
  await expect(historyHeading).toBeVisible()
  await expect(historyEntry(page, title).getByText(discomfortNote, { exact: true })).toBeVisible()
  await expectNoHorizontalOverflow(page)

  await historyEntry(page, title).getByRole('link', { name: 'Edit', exact: true }).click()
  await expect(reps).toHaveValue('9')
  await expect(rir).toHaveValue('2.5')
  await expect(discomfort).toHaveValue('2')
  await reps.fill('10')
  await page.getByRole('button', { name: 'Save changes', exact: true }).click()
  await expect(historyHeading).toBeVisible()

  await historyEntry(page, title).getByRole('button', { name: 'Copy', exact: true }).click()
  await expect(page.getByRole('spinbutton', { name: 'Weight (kg)', exact: true })).toHaveValue('60')
  await expect(reps).toHaveValue('10')
  // A copy repeats the plan, not the observations: discomfort starts unrecorded.
  await expect(discomfort).toHaveValue('')
  await page.getByLabel('Workout name', { exact: true }).fill(copyTitle)
  await page.getByRole('button', { name: 'Save draft', exact: true }).click()
  await expect(historyEntry(page, copyTitle)).toBeVisible()

  const downloadEvent = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Export CSV', exact: true }).click()
  const download = await downloadEvent
  const archive = testInfo.outputPath('synthetic-workouts.csv')
  await download.saveAs(archive)

  await historyEntry(page, title).getByRole('button', { name: 'Delete', exact: true }).click()
  await page.getByRole('button', { name: 'Delete workout', exact: true }).click()
  await expect(historyEntry(page, title)).toHaveCount(0)
  await expect(historyEntry(page, copyTitle)).toBeVisible()

  await page.getByRole('button', { name: 'Import CSV', exact: true }).click()
  const transfer = page.getByRole('dialog', { name: 'Import CSV', exact: true })
  await transfer.getByLabel('Workout CSV file', { exact: true }).setInputFiles(archive)
  await transfer.getByRole('button', { name: 'Import CSV', exact: true }).click()
  await expect(historyEntry(page, title)).toBeVisible()
  await expect(historyEntry(page, title).getByText(discomfortNote, { exact: true })).toBeVisible()
  await expect(historyEntry(page, copyTitle)).toHaveCount(1)
})
