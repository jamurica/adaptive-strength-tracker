import { expect, test } from '@playwright/test'
import type { Page, Route } from '@playwright/test'
import { runLabel, runSlot } from './isolation'

// Nothing that was typed may be lost, changed or recorded twice (review of the audit on the PC).
const API = '/api/v1'

interface Summary { id: string; title: string; set_count: number; status: string }

async function stored(page: Page, title: string) {
  const all = await (await page.request.get(`${API}/workouts`)).json() as Summary[]
  return all.filter((item) => item.title === title)
}

/** The first request reaches the server, but its answer is lost on the way back. */
async function loseFirstAnswer(page: Page, path: string) {
  let lose = true
  await page.route(`**${API}${path}`, async (route: Route) => {
    if (route.request().method() !== 'POST' || !lose) return route.fallback()
    lose = false
    await route.fetch()
    await route.abort('connectionreset')
  })
}

async function startWorkout(page: Page, title: string) {
  await page.goto('/#/workouts/new')
  await page.getByLabel('Workout name', { exact: true }).fill(title)
  await page.getByLabel('Search exercises', { exact: true }).fill('barbell bench')
  await page.getByRole('button', { name: 'Barbell Bench Press', exact: true }).click()
}

const quickEntry = (page: Page) => page.getByRole('textbox', { name: 'Quick entry', exact: true })
const weights = (page: Page) => page.getByRole('spinbutton', { name: 'Weight (kg)', exact: true })
const finish = (page: Page) => page.getByRole('button', { name: 'Finish workout', exact: true })

test('a workout is recorded once when the answer to the first save is lost', async ({ page }, testInfo) => {
  const title = `Synthetic lost answer (${runLabel(testInfo)})`
  await startWorkout(page, title)
  // Ctrl+Enter comes before the preview is read, and the sets are added as soon as it is.
  await quickEntry(page).pressSequentially('80x8, 7')
  await quickEntry(page).press('Control+Enter')
  await expect(weights(page)).toHaveCount(2)
  await expect(quickEntry(page)).toHaveValue('')

  await loseFirstAnswer(page, '/workouts')
  await finish(page).click()
  await expect(page.getByRole('alert')).toContainText('Could not reach the tracker')
  expect(await stored(page, title)).toHaveLength(1)
  await expect(finish(page)).toBeFocused()
  // Entries made since then belong to the same workout.
  await weights(page).nth(1).fill('82.5')
  await finish(page).click()
  await expect(page.getByRole('region', { name: 'After this workout', exact: true })).toBeVisible()
  const saved = await stored(page, title)
  expect(saved).toHaveLength(1)
  expect(saved[0]).toMatchObject({ status: 'completed', set_count: 2 })
  const workout = await (await page.request.get(`${API}/workouts/${saved[0].id}`)).json() as { exercises: { sets: { weight_kg: number }[] }[] }
  expect(workout.exercises[0].sets.map((set) => set.weight_kg)).toEqual([80, 82.5])

  // A workout deleted in the list has no result any more.
  await page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: title, exact: true }) })
    .getByRole('button', { name: 'Delete', exact: true }).click()
  await page.getByRole('button', { name: 'Delete workout', exact: true }).click()
  await expect(page.getByRole('region', { name: 'After this workout', exact: true })).toHaveCount(0)
})

test('a notebook is imported once when the answer to the first import is lost', async ({ page }, testInfo) => {
  const title = `Synthetic lost import ${runLabel(testInfo)}`
  await page.goto('/#/history/notebook')
  await page.getByRole('spinbutton', { name: 'Year', exact: true }).fill(String(1930 + runSlot(testInfo)))
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill(`05.03 ${title}\nBench press 80x8`)
  const run = page.locator('.notebook-actions button')
  // Ticked by hand, which also lets a workout in that the history has.
  const include = page.getByRole('checkbox', { name: 'Import this workout' })
  await include.uncheck()
  await expect(run).toBeDisabled()
  await include.check()
  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
  await loseFirstAnswer(page, '/notebook/import')
  await run.click()
  await expect(page.getByRole('alert')).toContainText('Could not reach the tracker')
  await expect(page.getByText('Already in your history', { exact: false })).toBeVisible()
  await expect(run).toBeDisabled()
  const saved = await stored(page, title)
  expect(saved).toHaveLength(1)
  await page.request.delete(`${API}/workouts/${saved[0].id}`)
})

test('a failed preview can be read again', async ({ page }) => {
  await page.goto('/#/history/notebook')
  await page.route(`**${API}/notebook/preview`, (route) => route.fulfill({ status: 500, contentType: 'text/plain', body: 'Internal Server Error' }))
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill('01.02\nBench press 80x8')
  // An error inside a running API is not reported as a stopped one.
  await expect(page.getByRole('alert')).toHaveText('The request could not be completed.')
  await page.unroute(`**${API}/notebook/preview`)
  await page.getByRole('button', { name: 'Try again', exact: true }).click()
  await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
})

test('a typed number stays as typed, and a refused one is shown', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop', 'A mouse wheel and a full keyboard belong to a computer.')
  const title = `Synthetic typed numbers (${runLabel(testInfo)})`
  await startWorkout(page, title)
  await page.getByRole('button', { name: 'Add set', exact: true }).click()
  const weight = weights(page).first()
  await weight.click()
  await page.keyboard.type('72,5')
  await expect(weight).toHaveValue('72.5')
  await weight.hover()
  const before = await page.evaluate(() => window.scrollY)
  await page.mouse.wheel(0, 40)
  await expect.poll(() => page.evaluate(() => window.scrollY)).not.toBe(before)
  await expect(weight).toHaveValue('72.5')
  await expect(weight).toBeFocused()
  await page.getByRole('spinbutton', { name: 'Reps', exact: true }).fill('8')

  // Enter in a field saves nothing in the middle of an entry.
  await weight.press('Enter')
  await expect(weight).toHaveValue('72.5')
  expect(await stored(page, title)).toHaveLength(0)

  // A value out of range in a folded section: the section opens instead of a silent refusal.
  const section = page.locator('.readiness-section')
  await section.locator('summary').click()
  await page.getByRole('spinbutton', { name: 'Energy (1–5)' }).fill('9')
  await section.locator('summary').click()
  await finish(page).click()
  await expect(page.getByRole('spinbutton', { name: 'Energy (1–5)' })).toBeFocused()
  expect(await stored(page, title)).toHaveLength(0)
})

test('AST asks only when something would be lost, and staying changes nothing', async ({ page }) => {
  await page.goto('/#/goals')
  await page.goto('/#/')
  await page.getByRole('link', { name: 'Start workout', exact: true }).click()
  let questions = 0
  let leave = false
  page.on('dialog', (dialog) => {
    questions += 1
    void (leave ? dialog.accept() : dialog.dismiss())
  })
  const name = page.getByLabel('Workout name', { exact: true })
  const main = page.getByRole('navigation', { name: 'Main navigation' })
  const typed = await name.inputValue()
  await name.fill('Synthetic question')
  await main.getByRole('link', { name: 'Goals', exact: true }).click()
  await expect(name).toHaveValue('Synthetic question')
  expect(questions).toBe(1)
  // The refused page is not in the history of the browser, so Back leads to the page before the form.
  leave = true
  await page.goBack()
  await expect(page.getByRole('heading', { name: 'Dashboard', level: 1 })).toBeVisible()
  expect(questions).toBe(2)

  await page.getByRole('link', { name: 'Start workout', exact: true }).click()
  await name.fill('Synthetic question')
  await name.fill(typed)
  await main.getByRole('link', { name: 'Goals', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Goals', level: 1 })).toBeVisible()
  expect(questions).toBe(2)
})
