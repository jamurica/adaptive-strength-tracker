import { expect, test } from '@playwright/test'
import { runSlot } from './isolation'
import { menuLink } from './menu'

test('records, edits and deletes a synthetic body measurement', async ({ page }, testInfo) => {
  // Body measurements have one row per date, so each execution uses its own date from Mar 10, 2026.
  const date = new Date(Date.UTC(2026, 2, 10 + runSlot(testInfo)))
  const measuredOn = date.toISOString().slice(0, 10)
  const shownDate = date.toLocaleDateString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC',
  })
  const entry = page.getByRole('listitem').filter({
    has: page.getByRole('heading', { name: shownDate, exact: true }),
  })

  await page.goto('/')
  await (await menuLink(page, 'Body measurements')).click()
  await expect(page.getByText(/at most 30 days earlier/)).toBeVisible()
  await page.getByRole('button', { name: 'Add measurement', exact: true }).click()
  const dialog = page.getByRole('dialog', { name: 'Add measurement', exact: true })
  // The keyboard starts in the first field, not at Close.
  await expect(dialog.getByLabel('Measurement date', { exact: true })).toBeFocused()
  await dialog.getByLabel('Measurement date', { exact: true }).fill(measuredOn)
  await dialog.getByRole('button', { name: 'Save measurement', exact: true }).click()
  await expect(dialog.getByText('Record body mass or at least one circumference.', { exact: true })).toBeVisible()

  await dialog.getByRole('spinbutton', { name: 'Body mass (kg)', exact: true }).fill('82.4')
  await dialog.getByRole('spinbutton', { name: 'Waist (cm)', exact: true }).fill('84.5')
  await dialog.getByRole('button', { name: 'Save measurement', exact: true }).click()
  await expect(dialog).toBeHidden()
  await expect(entry.getByText('82.4 kg', { exact: true })).toBeVisible()
  await expect(entry.getByText('84.5 cm', { exact: true })).toBeVisible()

  await entry.getByRole('button', { name: `Edit measurement from ${shownDate}`, exact: true }).click()
  const editor = page.getByRole('dialog', { name: 'Edit measurement', exact: true })
  await editor.getByRole('spinbutton', { name: 'Body mass (kg)', exact: true }).fill('81.9')
  await editor.getByRole('button', { name: 'Save measurement', exact: true }).click()
  await expect(editor).toBeHidden()
  await expect(entry.getByText('81.9 kg', { exact: true })).toBeVisible()

  const deleteEntry = async () => {
    await entry.getByRole('button', { name: `Delete measurement from ${shownDate}`, exact: true }).click()
    const warning = page.getByRole('dialog', { name: 'Delete measurement', exact: true })
    // Without a field it starts at the button that changes nothing.
    await expect(warning.getByRole('button', { name: 'Cancel', exact: true })).toBeFocused()
    await warning.getByRole('button', { name: 'Delete measurement', exact: true }).click()
    await expect(entry).toHaveCount(0)
  }

  // Body measurements have their own CSV, separate from the workout CSV.
  const downloadEvent = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Export CSV', exact: true }).click()
  const download = await downloadEvent
  expect(download.suggestedFilename()).toBe('ast-body-measurements.csv')
  const archive = testInfo.outputPath('synthetic-body-measurements.csv')
  await download.saveAs(archive)
  await deleteEntry()

  await page.getByRole('button', { name: 'Import CSV', exact: true }).click()
  const transfer = page.getByRole('dialog', { name: 'Import CSV', exact: true })
  await expect(transfer.getByLabel('Body measurement CSV file', { exact: true })).toBeFocused()
  await transfer.getByLabel('Body measurement CSV file', { exact: true }).setInputFiles(archive)
  await transfer.getByRole('button', { name: 'Import CSV', exact: true }).click()
  await expect(transfer).toBeHidden()
  await expect(page.getByText(/^1 measurement imported\./)).toBeVisible()
  await expect(entry.getByText('81.9 kg', { exact: true })).toBeVisible()
  await expect(entry.getByText('84.5 cm', { exact: true })).toBeVisible()

  await deleteEntry()
})
