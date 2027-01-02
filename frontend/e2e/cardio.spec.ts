import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { ownExercise, runLabel, runSlot } from './isolation'
import { menuLink } from './menu'

const API = '/api/v1'

async function expectNoHorizontalOverflow(page: Page) {
  const viewport = page.viewportSize()
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(viewport!.width)
}

/** Entries of a test go again, so that the weeks and the best ones of the next test are its own. */
async function removeCardio(page: Page, mine: (entry: { performed_on: string; notes: string | null }) => boolean) {
  const all = await (await page.request.get(`${API}/cardio`)).json() as { id: string; performed_on: string; notes: string | null }[]
  for (const entry of all.filter(mine)) await page.request.delete(`${API}/cardio/${entry.id}`)
}

test('adds, corrects and deletes a cardio entry, with its pace, chart and best values', async ({ page }, testInfo) => {
  const note = `Synthetic swim ${runLabel(testInfo)}`
  const entry = page.locator('.cardio-list li').filter({ hasText: note })
  try {
    await page.goto('/')
    await (await menuLink(page, 'Cardio')).click()
    await page.getByRole('button', { name: 'Add cardio', exact: true }).click()
    const dialog = page.getByRole('dialog', { name: 'Add cardio', exact: true })
    await dialog.getByRole('button', { name: 'Save cardio', exact: true }).click()
    await expect(dialog.getByText('Give a time or a distance.', { exact: true })).toBeVisible()
    // The distance stays the same when its unit changes with the kind.
    await dialog.getByRole('spinbutton', { name: 'Distance (km)', exact: true }).fill('0.6')
    await dialog.getByRole('combobox', { name: 'Kind', exact: true }).selectOption('pool')
    await expect(dialog.getByRole('spinbutton', { name: 'Distance (m)', exact: true })).toHaveValue('600')
    await dialog.getByRole('spinbutton', { name: 'Minutes', exact: true }).fill('25')
    await dialog.getByRole('textbox', { name: 'Notes', exact: true }).fill(note)
    await dialog.getByRole('button', { name: 'Save cardio', exact: true }).click()
    await expect(dialog).toBeHidden()
    await expect(entry.getByText('25 min · 600 m · 4:10 min/100 m', { exact: true })).toBeVisible()

    await entry.getByRole('button', { name: /^Edit Pool, / }).click()
    const editor = page.getByRole('dialog', { name: 'Edit cardio', exact: true })
    await editor.getByRole('spinbutton', { name: 'Minutes', exact: true }).fill('20')
    await editor.getByRole('button', { name: 'Save cardio', exact: true }).click()
    await expect(entry.getByText('20 min · 600 m · 3:20 min/100 m', { exact: true })).toBeVisible()

    await page.getByRole('combobox', { name: 'Kind', exact: true }).selectOption('pool')
    await expect(page.getByRole('heading', { name: 'Pool', level: 3 })).toBeVisible()
    await expect(page.locator('.recharts-bar')).toHaveCount(2)
    await page.getByRole('figure', { name: 'Distance per week' }).getByText('Data table').click()
    await expect(page.getByRole('region', { name: 'Distance per week, all values' })).toBeVisible()
    await expectNoHorizontalOverflow(page)

    // The dashboard counts it beside the workouts of this week.
    await page.goto('/')
    await expect(page.getByText(/^Cardio this week: /)).toBeVisible()
    await expectNoHorizontalOverflow(page)
    await page.getByRole('link', { name: 'Open cardio', exact: true }).click()

    await entry.getByRole('button', { name: /^Delete Pool, / }).click()
    await page.getByRole('dialog', { name: 'Delete cardio', exact: true }).getByRole('button', { name: 'Delete cardio', exact: true }).click()
    await expect(entry).toHaveCount(0)
  } finally {
    await removeCardio(page, (item) => item.notes === note)
  }
})

test('the notebook import adds only the cardio to a stored day, asks what is unclear and doubles nothing', async ({ page }, testInfo) => {
  const year = 1950 + runSlot(testInfo)
  const { name } = await ownExercise(page.request, testInfo, 'cardio press')
  const strength = `08.05\n${name}: 80x8 r2\n`
  const stored = await page.request.post(`${API}/notebook/import`, { data: { text: strength, year, today: '2026-12-22' } })
  expect(stored.status()).toBe(201)
  const [workout] = (await stored.json() as { workout_ids: string[] }).workout_ids
  const before = await (await page.request.get(`${API}/workouts/${workout}`)).json() as unknown
  const text = `${strength}Bieżnia 1.2 km 5:20 min\n09.05\nBasen 600m x25 min\n10.05\nRower 20 km 1:20\nRower 10 min poziom 5`
  const paste = async () => {
    await page.goto('/#/history')
    await page.getByRole('link', { name: 'Import notebook', exact: true }).click()
    await page.getByRole('spinbutton', { name: 'Year', exact: true }).fill(String(year))
    await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill(text)
  }
  try {
    await paste()
    await expect(page.getByText('4 cardio entries found, 4 to import.', { exact: true })).toBeVisible()
    await expect(page.getByText('2 cardio entries to check.', { exact: true })).toBeVisible()
    await expect(page.getByText('5 min 20 s · 1.2 km · 4:27 min/km', { exact: true })).toBeVisible()
    await expect(page.getByText('25 min · 600 m · 4:10 min/100 m', { exact: true })).toBeVisible()
    const importButton = page.getByRole('button', { name: /^Import/ })
    await expect(importButton).toBeDisabled()
    await page.getByRole('button', { name: '1 h 20 min · 20 km · 15 km/h', exact: true }).click()
    await expect(page.getByRole('spinbutton', { name: 'Hours, line 7', exact: true })).toHaveValue('1')
    // One more number asks, and what was read can be confirmed as it is.
    await page.getByRole('button', { name: 'Keep 10 min', exact: true }).click()
    // A corrected value keeps the focus and what is typed while the preview is read again.
    const minutes = page.getByRole('spinbutton', { name: 'Minutes, line 5', exact: true })
    await minutes.fill('')
    await minutes.pressSequentially('24', { delay: 60 })
    await expect(page.getByText('24 min · 600 m · 4:00 min/100 m', { exact: true })).toBeVisible()
    await expect(minutes).toBeFocused()
    await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
    await expectNoHorizontalOverflow(page)
    await page.getByRole('button', { name: 'Import 4 cardio entries', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Cardio', level: 1 })).toBeVisible()
    await expect(page.getByText('4 cardio entries imported.', { exact: true })).toBeVisible()
    expect(await (await page.request.get(`${API}/workouts/${workout}`)).json()).toEqual(before)

    await paste()
    await expect(page.getByText('4 cardio entries found, 0 to import.', { exact: true })).toBeVisible()
    await expect(page.getByText(/^Already in your cardio/)).toHaveCount(4)
    await expect(importButton).toBeDisabled()
  } finally {
    await removeCardio(page, (item) => item.performed_on.startsWith(`${year}-05-`))
    await page.request.delete(`${API}/workouts/${workout}`)
  }
})
