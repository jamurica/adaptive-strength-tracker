import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page } from '@playwright/test'
import { ownExercise, runLabel, runSlot } from './isolation'

const API = '/api/v1'

interface StoredSet { weight_kg: number | null; repetitions: number; rir: number | null; set_type: string; notes: string | null }
interface StoredExercise { exercise_name: string; original_name: string; equipment_id: string | null; notes: string | null; sets: StoredSet[] }
interface StoredWorkout { id: string; title: string; performed_on: string; status: string; exercises: StoredExercise[] }

async function created<T>(response: Awaited<ReturnType<APIRequestContext['post']>>): Promise<T> {
  expect(response.status(), await response.text()).toBe(201)
  return response.json() as Promise<T>
}

async function expectNoHorizontalOverflow(page: Page) {
  const viewport = page.viewportSize()
  expect(viewport).not.toBeNull()
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(viewport!.width)
}

async function pasteNotebook(page: Page, year: number, text: string) {
  await page.goto('/#/history')
  await page.getByRole('link', { name: 'Import notebook', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Import notebook', level: 1 })).toBeVisible()
  await page.getByRole('spinbutton', { name: 'Year', exact: true }).fill(String(year))
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill(text)
}

test('notebook import confirms names and equipment, then recognizes them and skips the duplicate', async ({ page }, testInfo) => {
  // Each execution has its own year, names, gym and equipment in the shared test database.
  const label = runLabel(testInfo)
  const year = 1950 + runSlot(testInfo)
  const gym = `Synthetic notebook gym ${label}`
  const benchName = `Synthetic bench thing ${label}`
  const newName = `Synthetic zorb row ${label}`
  const equipmentName = `Synthetic notebook bar (${label})`
  const press = (await ownExercise(page.request, testInfo, 'notebook press')).name
  const equipment = await created<{ id: string }>(await page.request.post(`${API}/equipment`, {
    data: { name: equipmentName, gym_name: gym, equipment_type: 'barbell', loading_convention: 'total', execution: 'bilateral' },
  }))
  const text = [
    `03.02 ${gym}`,
    `${benchName}: 80x8, 75x9,9`,
    'Superset {',
    'Triceps pushdown 30x12(!)',
    'DB lateral raise 10x15 (BARK!) }',
    `${newName}: 60x10(2)`,
    'Plank 60 s, 45 s',
  ].join('\n')

  await pasteNotebook(page, year, text)
  const importButton = page.getByRole('button', { name: /^Import/ })
  await expect(page.getByText('1 workout found, 1 to import with 4 exercises and 7 sets.', { exact: true })).toBeVisible()
  await expect(page.getByText('2 names to confirm.', { exact: true })).toBeVisible()
  await expect(page.getByText('1 warning: shown at its workout, nothing blocked.', { exact: true })).toBeVisible()
  await expect(page.getByText(/Line 7: A line without sets\. Skipped\./)).toBeVisible()
  await expect(importButton).toBeDisabled()

  // An uncertain or unrecognized name is confirmed from the catalog, the other becomes a new exercise.
  await page.getByRole('searchbox', { name: `Search the catalog for “${benchName}”`, exact: true }).fill(press)
  await page.getByRole('list', { name: `Catalog results for “${benchName}”`, exact: true })
    .getByRole('button', { name: press, exact: true }).click()
  await expect(page.getByRole('checkbox', { name: `Remember “${benchName}”`, exact: true })).toBeChecked()
  await page.getByRole('combobox', { name: `Exercise for “${newName}”`, exact: true })
    .selectOption({ label: 'New provisional exercise' })
  await page.getByRole('combobox', { name: `Equipment for ${benchName} · ${gym}`, exact: true })
    .selectOption(equipment.id)

  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
  const workout = page.getByRole('article')
  await expect(workout.getByText('80 kg × 8', { exact: true })).toBeVisible()
  await expect(workout.getByText('75 kg × 9', { exact: true })).toHaveCount(2)
  await expect(workout.getByText('30 kg × 12 · RIR 1', { exact: true })).toBeVisible()
  await expect(workout.getByText('Superset 1 with Dumbbell Lateral Raise', { exact: true })).toBeVisible()
  await expect(workout.getByText('10 kg × 15 · note “BARK!”', { exact: true })).toBeVisible()
  await expect(workout.getByText(`${newName} (new, awaiting review)`, { exact: true })).toBeVisible()
  await expectNoHorizontalOverflow(page)

  await page.getByRole('button', { name: 'Import 1 workout', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Training history', level: 1 })).toBeVisible()
  await expect(page.getByText('1 workout with 7 sets imported. 6 working sets without an RIR.', { exact: true })).toBeVisible()
  await expect(page.getByRole('heading', { name: gym, exact: true })).toBeVisible()

  const summaries = await (await page.request.get(`${API}/workouts`)).json() as { id: string; title: string }[]
  const [summary] = summaries.filter((item) => item.title === gym)
  const stored = await (await page.request.get(`${API}/workouts/${summary.id}`)).json() as StoredWorkout
  expect([stored.performed_on, stored.status]).toEqual([`${year}-02-03`, 'completed'])
  const [bench, pushdown, raise, zorb] = stored.exercises
  expect([bench.exercise_name, bench.original_name, bench.equipment_id]).toEqual([press, benchName, equipment.id])
  expect(bench.sets.map((item) => [item.weight_kg, item.repetitions])).toEqual([[80, 8], [75, 9], [75, 9]])
  expect([pushdown.notes, pushdown.sets[0].rir]).toEqual(['Superset 1 with Dumbbell Lateral Raise', 1])
  expect([raise.notes, raise.sets[0].notes]).toEqual(['Superset 1 with Cable Triceps Pushdown', 'BARK!'])
  expect([zorb.exercise_name, zorb.sets.length]).toEqual([newName, 2])

  // The same page again: the remembered and new names are recognized and the workout is a duplicate.
  await pasteNotebook(page, year, text)
  await expect(page.getByText('Nothing is selected for import.', { exact: true })).toBeVisible()
  // Names that need nothing are folded away.
  await page.getByText(/names recognized\. Check or change/).click()
  const names = page.getByRole('list', { name: 'Recognized names', exact: true })
  await expect(names.getByRole('listitem').filter({ hasText: benchName }).getByText('Remembered', { exact: true })).toBeVisible()
  await expect(names.getByRole('listitem').filter({ hasText: newName }).getByText('Recognized', { exact: true })).toBeVisible()
  await expect(page.getByText(/Already in your history with the same sets/)).toBeVisible()
  await expect(page.getByRole('checkbox', { name: 'Import this workout', exact: true })).not.toBeChecked()
  // The equipment used last time at this gym is now suggested.
  await expect(page.getByRole('combobox', { name: `Equipment for ${benchName} · ${gym}`, exact: true }))
    .toHaveValue(equipment.id)
  await expect(page.getByRole('button', { name: /^Import/ })).toBeDisabled()
  await expectNoHorizontalOverflow(page)
})

test('notebook import keeps typed text and focus while the preview updates', async ({ page }, testInfo) => {
  const label = runLabel(testInfo)
  const year = 1950 + runSlot(testInfo)
  const title = `Synthetic push day ${label}`
  // A different workout already stored on the first date, imported through the API.
  await created(await page.request.post(`${API}/notebook/import`, {
    data: { text: '05.03\nBench press 60x12', year, today: '2026-12-22' },
  }))

  await pasteNotebook(page, year, '05.03\nBench press 80x8\n06.03\nBench press 82.5x8')
  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
  const [first, second] = [page.getByRole('article').nth(0), page.getByRole('article').nth(1)]
  await expect(first.getByText(/already has a different workout on this date/)).toBeVisible()
  await expect(page.getByText(/1 workout to import on a date that already has a workout/)).toBeVisible()
  await expect(second.getByText(/already has a different workout/)).toHaveCount(0)

  // Each key starts a new preview; the field stays mounted, focused and complete.
  const titleField = first.getByRole('textbox', { name: 'Title', exact: true })
  await expect(titleField).toHaveValue(`Notebook workout 05.03.${year}`)
  await titleField.fill('')
  await titleField.pressSequentially(title, { delay: 60 })
  await expect(titleField).toBeFocused()
  await expect(titleField).toHaveValue(title)

  // Leaving a workout out keeps every card on screen and the box unticked at once.
  const include = second.getByRole('checkbox', { name: 'Import this workout', exact: true })
  await include.uncheck()
  await expect(page.getByRole('article')).toHaveCount(2)
  await expect(include).not.toBeChecked()
  await expect(page.getByText('2 workouts found, 1 to import with 1 exercise and 1 set.', { exact: true })).toBeVisible()
  await expect(titleField).toHaveValue(title)

  // A year the dates cannot be read with says so.
  const yearField = page.getByRole('spinbutton', { name: 'Year', exact: true })
  await yearField.fill('19')
  await expect(page.getByText('Enter a year from 1900 to 2100 to read the dates.', { exact: true })).toBeVisible()
  await yearField.fill(String(year))
  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()

  await page.getByRole('button', { name: 'Import 1 workout', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Training history', level: 1 })).toBeVisible()
  const summaries = await (await page.request.get(`${API}/workouts`)).json() as { id: string; title: string }[]
  const [summary] = summaries.filter((item) => item.title === title)
  const stored = await (await page.request.get(`${API}/workouts/${summary.id}`)).json() as StoredWorkout & { notes: string }
  expect([stored.performed_on, stored.notes]).toEqual([`${year}-03-05`, 'Imported from a notebook.'])
})

test('a readiness line is previewed, refused when wrong, and stored with the workout', async ({ page }, testInfo) => {
  const year = 1950 + runSlot(testInfo)
  const title = `Synthetic readiness day ${runLabel(testInfo)}`
  const { name } = await ownExercise(page.request, testInfo, 'readiness press')
  const notes = (readiness: string) => `07.04 ${title}\n${readiness}\n${name}: 80x8 r2, 7(!)`

  await pasteNotebook(page, year, notes('sen 7,5, energia 9, zakwasy 2'))
  const workout = page.getByRole('article')
  await expect(workout.getByText('soreness 2', { exact: true })).toBeVisible()
  await expect(workout.getByText('Line 2: Sleep must be a number of hours from 0 to 24. Write a dot for decimals, as in 7.5. “sen 7,5”')).toBeVisible()
  await expect(workout.getByText('Line 2: Energy must be a whole number from 1 to 5. “energia 9”')).toBeVisible()
  await expect(page.getByText('2 problems to fix.', { exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: /^Import/ })).toBeDisabled()

  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill(notes('sen 7.5, energia 3, zakwasy 2'))
  await expect(workout.getByText('sleep 7.5 h · energy 3 · soreness 2', { exact: true })).toBeVisible()
  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
  await expectNoHorizontalOverflow(page)
  await page.getByRole('button', { name: 'Import 1 workout', exact: true }).click()
  // Every working set has an RIR, so nothing is said about it.
  await expect(page.getByText('1 workout with 2 sets imported.', { exact: true })).toBeVisible()

  const summaries = await (await page.request.get(`${API}/workouts`)).json() as { id: string; title: string }[]
  await page.goto(`/#/workouts/${summaries.find((item) => item.title === title)!.id}`)
  await page.getByText('Readiness and notes', { exact: true }).click()
  await expect(page.getByRole('spinbutton', { name: 'Sleep (hours)' })).toHaveValue('7.5')
  await expect(page.getByRole('spinbutton', { name: 'Energy (1–5)' })).toHaveValue('3')
  await expect(page.getByRole('spinbutton', { name: 'Soreness (1–5)' })).toHaveValue('2')
})

test('notes of December pasted in January offer the year before with one button', async ({ page }) => {
  await page.clock.setFixedTime(new Date(2027, 0, 2, 12))
  await page.goto('/#/history/notebook')
  const year = page.getByRole('spinbutton', { name: 'Year', exact: true })
  await expect(year).toHaveValue('2027')
  const offer = page.getByRole('button', { name: 'Read the dates with 2026' })
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill('28.12\nBench press 80x5\n01.01\nBench press 80x6')
  await expect(page.getByText('A date without a year is after today in 2027, but not in 2026.')).toBeVisible()
  // Nothing changes before the button is used.
  await expect(year).toHaveValue('2027')
  await expect(page.getByLabel('Date', { exact: true }).first()).toHaveValue('2027-12-28')
  await offer.focus()
  await page.keyboard.press('Enter')
  await expect(year).toHaveValue('2026')
  await expect(year).toBeFocused()
  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
  await expect(page.getByLabel('Date', { exact: true })).toHaveCount(2)
  await expect(page.getByLabel('Date', { exact: true }).first()).toHaveValue('2026-12-28')
  await expect(page.getByLabel('Date', { exact: true }).last()).toHaveValue('2027-01-01')
  await expect(offer).toHaveCount(0)
  await expectNoHorizontalOverflow(page)
})
