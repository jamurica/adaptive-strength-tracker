import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { runLabel, runSlot } from './isolation'

const API = '/api/v1'

interface Summary { id: string; title: string; set_count: number }

async function stored(page: Page, title: string) {
  const all = await (await page.request.get(`${API}/workouts`)).json() as Summary[]
  return all.filter((item) => item.title === title)
}

async function searchFor(page: Page, typed: string, first: string) {
  await page.getByLabel('Search exercises', { exact: true }).fill(typed)
  await expect(page.locator('.enter-picks .search-result').first()).toHaveAccessibleName(first)
}

test('a workout typed on the keyboard is saved with its result', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop', 'On a phone the focus stays, so that its keyboard does not open.')
  const title = `Synthetic keyboard workout (${runLabel(testInfo)})`
  // A day of its own, later than the sets of other tests, so that the record belongs to this workout.
  const day = `${2700 + runSlot(testInfo)}-05-12`
  await page.goto('/#/')
  await page.getByRole('link', { name: 'Start workout', exact: true }).click()
  await page.getByLabel('Workout name', { exact: true }).fill(title)
  await page.getByLabel('Training date', { exact: true }).fill(day)

  await searchFor(page, 'romanian', 'Barbell Romanian Deadlift')
  await page.keyboard.press('Enter')
  const entries = page.getByRole('textbox', { name: 'Quick entry', exact: true })
  await expect(entries).toBeFocused()
  await page.keyboard.type('100x8, 8')
  await expect(page.getByText('2 sets ready to add.', { exact: true })).toBeVisible()
  await page.keyboard.press('Control+Enter')
  await expect(entries).toBeFocused()
  await expect(entries).toBeInViewport()
  await page.keyboard.press('Tab')
  await expect(page.getByLabel('Search exercises', { exact: true })).toBeFocused()
  await searchFor(page, 'lateral raise', 'Dumbbell Lateral Raise')
  await page.keyboard.press('Enter')
  await expect(entries.nth(1)).toBeFocused()
  await page.keyboard.type('10x15')
  await expect(page.getByText('1 set ready to add.', { exact: true })).toBeVisible()

  // The sets still in the field would be missing from the saved workout, so nothing is saved.
  await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
  await expect(entries.nth(1)).toBeFocused()
  expect(await entries.nth(1).evaluate((field: HTMLTextAreaElement) => field.validationMessage)).toContain('not in the workout yet')
  expect(await stored(page, title)).toHaveLength(0)
  await page.keyboard.press('Control+Enter')
  await page.getByRole('button', { name: 'Finish workout', exact: true }).click()

  const result = page.getByRole('region', { name: 'After this workout', exact: true })
  await expect(result.getByRole('heading', { name: new RegExp(`^${title.replace(/[()]/g, '\\$&')}`) })).toBeVisible()
  await expect(result.getByRole('heading', { name: 'New records' })).toBeVisible()
  await expect(result.getByRole('link', { name: 'Open the next workout' })).toBeVisible()
  const [workout] = await stored(page, title)
  expect(workout.set_count).toBe(3)
  // The result has an address of its own, so a reload keeps it.
  await page.reload()
  await expect(result.getByRole('heading', { name: 'New records' })).toBeVisible()
  await page.request.delete(`${API}/workouts/${workout.id}`)
})

test('the result names the improved records and the proposal of the workout', async ({ page }, testInfo) => {
  const slot = runSlot(testInfo)
  const gym = `Synthetic result gym ${runLabel(testInfo)}`
  // Equipment of its own keeps the records of other tests out of this group.
  const equipment = await page.request.post(`${API}/equipment`, {
    data: { name: `Synthetic result bar ${runLabel(testInfo)}`, gym_name: gym, equipment_type: 'barbell', loading_convention: 'total', execution: 'bilateral' },
  })
  expect(equipment.status()).toBe(201)
  const { id: equipmentId } = await equipment.json() as { id: string }
  const [exercise] = await (await page.request.get(`${API}/exercises`, { params: { q: 'Barbell Bench Press' } })).json() as { id: string }[]
  const year = 1910 + slot
  const earlier = await page.request.post(`${API}/workouts`, {
    data: {
      title: 'Synthetic earlier result', performed_on: `${year}-03-01`, status: 'completed',
      exercises: [{
        exercise_id: exercise.id, equipment_id: equipmentId, loading_convention: 'total', execution: 'bilateral',
        sets: [{ set_type: 'working', status: 'completed', weight_kg: 80, repetitions: 8 }],
      }],
    },
  })
  expect(earlier.status(), await earlier.text()).toBe(201)

  await page.goto('/#/history/notebook')
  await page.getByRole('spinbutton', { name: 'Year', exact: true }).fill(String(year))
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill(`05.03 ${gym}\nBench press 82.5x8`)
  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Import 1 workout', exact: true }).click()
  const result = page.getByRole('region', { name: 'After this workout', exact: true })
  await expect(result).toContainText('Heaviest load: 82.5 kg, before 80 kg on Mar 1, ')
  await expect(result).toContainText('Estimated 1RM')
  await expect(result).toContainText('No saved proposal was waiting for this workout.')
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(page.viewportSize()!.width)
})

test('an uncertain name is confirmed with one click', async ({ page }) => {
  await page.goto('/#/history/notebook')
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill('01.02\nLatral raise 10x15')
  await expect(page.getByText('1 name to confirm.', { exact: true })).toBeVisible()
  const pick = page.getByRole('button', { name: 'Dumbbell Lateral Raise for “Latral raise”', exact: true })
  await pick.click()
  await expect(pick).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
})

test('unsaved entries are not lost by a link or the Back button', async ({ page }) => {
  await page.goto('/#/')
  await page.getByRole('link', { name: 'Start workout', exact: true }).click()
  const name = page.getByLabel('Workout name', { exact: true })
  await name.fill('Synthetic unsaved workout')
  const questions: string[] = []
  let answer = false
  page.on('dialog', (dialog) => {
    questions.push(dialog.message())
    void (answer ? dialog.accept() : dialog.dismiss())
  })
  const main = page.getByRole('navigation', { name: 'Main navigation' })
  await main.getByRole('link', { name: 'Goals', exact: true }).click()
  await expect.poll(() => questions.length).toBe(1)
  await expect(name).toHaveValue('Synthetic unsaved workout')
  await expect(page).toHaveURL(/#\/workouts\/new$/)
  await page.evaluate(() => window.history.back())
  await expect.poll(() => questions.length).toBe(2)
  await expect(name).toHaveValue('Synthetic unsaved workout')
  answer = true
  await main.getByRole('link', { name: 'Goals', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Goals', level: 1 })).toBeVisible()
  expect(questions).toHaveLength(3)
  expect(questions[0]).toContain('not saved')
  // Nothing to lose: no question.
  await main.getByRole('link', { name: 'Equipment', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Equipment', level: 1 })).toBeVisible()
  expect(questions).toHaveLength(3)
})

test('a stopped API is named with the way to start it, and every page has its own title', async ({ page }) => {
  await page.goto('/#/goals')
  await expect(page).toHaveTitle('Goals · AST')
  const icon = await page.locator('link[rel="icon"]').getAttribute('href')
  const answer = await page.request.get(icon!)
  expect(answer.status()).toBe(200)
  expect(answer.headers()['content-type']).toContain('image/svg+xml')
  // This is what the development server answers when nothing listens behind it.
  await page.route('**/api/v1/planning/next-workout**', (route) => route.fulfill({ status: 500, body: '' }))
  await page.goto('/#/next-workout')
  await expect(page).toHaveTitle('Next workout · AST')
  await expect(page.getByRole('alert').first()).toContainText('start.ps1')
})
