import { statSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import type { Locator, Page, TestInfo } from '@playwright/test'

// DEFAULT_END in scripts/seed_demo.py. The browser clock stands still on this day, so the pages'
// default dates match the demo history whenever the script runs.
const demoDay = '2026-12-16'
const maxBytes = 300 * 1024

async function capture(page: Page, testInfo: TestInfo, name: string, part: Page | Locator = page) {
  await expect(page.locator('.loading')).toHaveCount(0)
  await page.mouse.move(0, 0)
  const path = fileURLToPath(new URL(`../../docs/images/${name}-${testInfo.project.name}.png`, import.meta.url))
  await part.screenshot({ path, animations: 'disabled' })
  expect(statSync(path).size, `${path} is too large`).toBeLessThan(maxBytes)
}

/** Desktop images with more content use a taller window, so the sidebar still fills the height. */
async function resize(page: Page, testInfo: TestInfo, height: number) {
  if (testInfo.project.name === 'desktop') await page.setViewportSize({ width: 1280, height })
}

/** Scroll so that the element starts just below the top edge of the window. */
async function scrollTo(locator: Locator) {
  await locator.evaluate((element) => window.scrollTo(0, element.getBoundingClientRect().top + window.scrollY - 16))
}

async function exerciseId(page: Page, name: string) {
  const response = await page.request.get('/api/v1/exercises', { params: { q: name } })
  const exercises = await response.json() as { id: string; canonical_name: string }[]
  return exercises.find((item) => item.canonical_name === name)!.id
}

test.beforeEach(async ({ page }) => {
  await page.clock.setFixedTime(new Date(`${demoDay}T12:00:00Z`))
})

test('dashboard', async ({ page }, testInfo) => {
  // The server's own date can be later than the demo.
  await page.route('**/planning/next-workout', (route) => route.continue({ url: `${route.request().url()}?as_of=2026-12-18` }))
  await page.goto('/')
  const overview = page.locator('.overview-panel')
  await expect(overview).toBeVisible()
  await expect(page.locator('.next-summary li').first()).toBeVisible()
  await resize(page, testInfo, await page.evaluate(() => document.documentElement.scrollHeight))
  if (testInfo.project.name === 'mobile') await scrollTo(page.locator('.metrics').first())
  await capture(page, testInfo, 'dashboard')
})

test('workout editor', async ({ page }, testInfo) => {
  const response = await page.request.get('/api/v1/workouts')
  const workouts = await response.json() as { id: string; title: string; status: string }[]
  const workout = workouts.find((item) => item.status === 'completed' && item.title.endsWith('Upper A'))!
  await resize(page, testInfo, 1660)
  await page.goto(`/#/workouts/${workout.id}`)
  const heading = page.getByRole('heading', { name: 'Barbell Bench Press', exact: true })
  await expect(heading).toBeVisible()
  // Quick entry with a preview of typed notation; nothing is added or saved.
  const editor = page.locator('.exercise-editor').filter({ has: heading })
  await editor.getByRole('textbox', { name: 'Quick entry', exact: true }).fill('85x5, 82.5x6(!), 6(X)')
  await expect(editor.getByRole('region', { name: 'Quick entry preview', exact: true })).toBeVisible()
  const quickEntry = editor.locator('.quick-entry')
  if (testInfo.project.name === 'mobile') await scrollTo(quickEntry)
  // On desktop, end the window just below quick entry, with the gym and the recorded sets above it.
  else await quickEntry.evaluate((element) => window.scrollTo(0, element.getBoundingClientRect().bottom + window.scrollY - window.innerHeight + 32))
  await capture(page, testInfo, 'workout-editor')
})

// A synthetic page of notebook text, dated within the demo history and unlike any demo workout.
const notebookText = [
  '08.12 Synthetic demo gym',
  'sen 7.5, energia 4, zakwasy 2',
  'Bench press: 80x8, 82.5x6(!), 6(X)',
  'Incline DB pres 30x10(2), 9 r1',
  'Superset {',
  'Triceps pushdown 30x12(!)',
  'DB lateral raise 10x15 (slow) }',
  'Bieżnia 1.5 km 8:15 min',
  '',
  '10.12',
  'Assisted pull up',
  '+20 x 8, 7(X)',
  'Lat pulldown dropset: 60x10, 50x8, 40x8',
  'Zercher carry thing: 60x20(3)',
  '',
  '11.12',
  'Basen 800m x30 min',
  'Rower 20 km 1:20',
].join('\n')

test('notebook import', async ({ page }, testInfo) => {
  await page.goto('/#/history/notebook')
  const text = page.getByRole('textbox', { name: 'Notebook text', exact: true })
  await text.fill(notebookText)
  await text.evaluate((element) => { element.scrollTop = 0 })
  await expect(page.getByText('2 workouts found, 2 to import with 7 exercises and 16 sets.', { exact: true })).toBeVisible()
  // Confirm the uncertain name with its first suggestion; the unrecognized one is left to confirm.
  await page.getByRole('button', { name: / for “Incline DB pres”$/ }).first().click()
  await expect(page.getByText('1 name to confirm and 1 cardio entry to check.', { exact: true })).toBeVisible()
  await page.getByRole('combobox', { name: 'Gym', exact: true }).first().selectOption({ label: 'Synthetic demo gym' })
  await expect(page.locator('.notebook-workout').nth(1).getByRole('heading', { level: 3 })).toContainText('Synthetic demo gym')
  await expect(page.getByText('1 name to confirm and 1 cardio entry to check.', { exact: true })).toBeVisible()
  await expect(page.locator('.notebook-workout')).toHaveCount(5)
  if (testInfo.project.name === 'desktop') {
    const cardio = page.locator('.notebook-workouts').filter({ has: page.getByRole('heading', { name: 'Cardio', exact: true }) })
    // The bar with the status would cover the last entry.
    const hidden = await page.addStyleTag({ content: '.notebook-actions { visibility: hidden }' })
    await capture(page, testInfo, 'notebook-cardio', cardio)
    await hidden.evaluate((element) => (element as HTMLElement).remove())
  }
  if (testInfo.project.name === 'desktop') {
    // For the README: the text and the names to confirm.
    await resize(page, testInfo, 1240)
    await page.evaluate(() => window.scrollTo(0, 0))
    await capture(page, testInfo, 'notebook-import-top')
  }
  await resize(page, testInfo, Math.min(2400, await page.evaluate(() => document.documentElement.scrollHeight)))
  if (testInfo.project.name === 'mobile') await scrollTo(page.locator('.notebook-workout').first())
  else await page.evaluate(() => window.scrollTo(0, 0))
  await capture(page, testInfo, 'notebook-import')
})

test('cardio', async ({ page }, testInfo) => {
  await page.goto('/#/cardio')
  await expect(page.locator('.recharts-bar')).toHaveCount(2)
  await resize(page, testInfo, 1500)
  if (testInfo.project.name === 'mobile') await scrollTo(page.locator('.cardio-chart').first())
  await capture(page, testInfo, 'cardio')
})

test('a year', async ({ page }, testInfo) => {
  await page.goto('/#/history/year')
  const days = page.locator('.year-grid a')
  await expect(days.first()).toBeVisible()
  // A day with both, by the keyboard, so that its line stands above the calendar on a phone too.
  await days.filter({ has: page.locator('[data-cardio][data-level]') }).last().focus()
  await expect(page.locator('.year-day')).toContainText('cardio')
  await scrollTo(page.locator(testInfo.project.name === 'mobile' ? '.year-panel' : 'main'))
  await capture(page, testInfo, 'year-calendar')
})

test('history', async ({ page }, testInfo) => {
  await page.goto('/#/history')
  await page.getByRole('button', { name: 'Calendar', exact: true }).click()
  await expect(page.locator('.history-row').first()).toBeVisible()
  if (testInfo.project.name === 'mobile') await scrollTo(page.locator('.history-controls'))
  await capture(page, testInfo, 'history')
})

test('month summary', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'mobile', 'The guide shows the page and its print on the PC.')
  await page.goto('/#/history/month/2026-11')
  await expect(page.locator('.month-rules')).toBeVisible()
  await resize(page, testInfo, await page.evaluate(() => document.documentElement.scrollHeight))
  await capture(page, testInfo, 'month-summary')
  // As wide as an A4 page without its margins.
  await page.emulateMedia({ media: 'print' })
  await page.setViewportSize({ width: 711, height: 1040 })
  await capture(page, testInfo, 'month-summary-print', page.locator('.month-page'))
})

test('records', async ({ page }, testInfo) => {
  await page.goto(`/#/exercises/${await exerciseId(page, 'Barbell Bench Press')}/records`)
  const table = page.locator('.records-group').first()
  await expect(table).toBeVisible()
  if (testInfo.project.name === 'mobile') await scrollTo(table)
  await capture(page, testInfo, 'records')
})

test('strength chart', async ({ page }, testInfo) => {
  await page.goto(`/#/exercises/${await exerciseId(page, 'Barbell Bench Press')}/progress`)
  await expect(page.locator('.recharts-line')).toHaveCount(3)
  await scrollTo(page.locator(testInfo.project.name === 'mobile' ? '.records-group' : '.history-controls').first())
  await capture(page, testInfo, 'strength-chart')
  if (testInfo.project.name === 'desktop') await capture(page, testInfo, 'strength-chart-only', page.getByRole('figure').first())
})

test('muscle volume', async ({ page }, testInfo) => {
  await resize(page, testInfo, 1900)
  await page.goto('/#/analytics/volume')
  const table = page.getByRole('region', { name: 'Direct sets per muscle and week', exact: true })
  await table.getByRole('button', { name: 'Quadriceps', exact: true }).click()
  await expect(page.locator('.recharts-bar').first()).toBeVisible()
  if (testInfo.project.name === 'mobile') await scrollTo(page.getByRole('heading', { name: /^Quadriceps/ }))
  await capture(page, testInfo, 'muscle-volume')
})

test('muscle map', async ({ page }, testInfo) => {
  await resize(page, testInfo, 1240)
  await page.goto('/#/analytics/map')
  const front = page.getByRole('group', { name: 'Body regions, front view', exact: true })
  const shoulders = front.getByRole('button', { name: /^Shoulders/ })
  await shoulders.locator('path').first().click()
  await expect(page.getByRole('region', { name: 'Region details: Shoulders', exact: true })).toBeVisible()
  if (testInfo.project.name === 'mobile') await scrollTo(page.getByRole('region', { name: 'Weighted sets by body region' }))
  // Leave the region, so that its tooltip does not cover the figure.
  await shoulders.blur()
  await capture(page, testInfo, 'muscle-map')
})

test('period comparison', async ({ page }, testInfo) => {
  await resize(page, testInfo, 1250)
  await page.goto('/#/analytics/compare')
  const totals = page.locator('.records-group').first()
  await expect(totals).toBeVisible()
  if (testInfo.project.name === 'mobile') await scrollTo(totals)
  await capture(page, testInfo, 'period-comparison')
})

// The server's own date can be later than the demo, so the page gets a date two days after its last workout.
async function openNextWorkout(page: Page) {
  await page.goto('/#/next-workout')
  await page.getByLabel('Workout date').fill('2026-12-18')
  await expect(page.getByRole('heading', { name: 'Workout for Dec 18, 2026', level: 2 })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Proposed exercises' })).toHaveAttribute('aria-busy', 'false')
  await page.getByLabel('Workout date').blur()
}

test('next workout', async ({ page }, testInfo) => {
  await openNextWorkout(page)
  if (testInfo.project.name === 'desktop') {
    // The first picture of the README: the first three exercises, whole.
    await resize(page, testInfo, 1010)
    await capture(page, testInfo, 'next-workout-top')
  }
  await resize(page, testInfo, Math.min(3000, await page.evaluate(() => document.documentElement.scrollHeight)))
  if (testInfo.project.name === 'mobile') await scrollTo(page.getByRole('region', { name: 'Proposed exercises' }))
  await capture(page, testInfo, 'next-workout')
})

test('next workout print', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'mobile', 'The printed sheet does not depend on the screen size.')
  await openNextWorkout(page)
  await page.emulateMedia({ media: 'print' })
  await expect(page.locator('.print-sheet')).toBeVisible()
  await capture(page, testInfo, 'next-workout-print')
})

// The server's own date can be later than the demo, so the page is told the day of the demo.
test('lighter week', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'mobile', 'The user guide shows this page on a desktop screen.')
  const added = await page.request.post('/api/v1/lighter-weeks', { data: { starts_on: '2026-12-17' } })
  expect(added.status()).toBe(201)
  const { weeks: [week] } = await added.json() as { weeks: { id: string }[] }
  try {
    await page.route('**/lighter-weeks', async (route) => {
      const response = await route.fetch()
      const data = await response.json() as { weeks: object[] }
      await route.fulfill({ response, json: { ...data, today: '2026-12-18', weeks: data.weeks.map((item) => ({ ...item, state: 'current', can_end: true })) } })
    })
    await openNextWorkout(page)
    await page.locator('.lighter-week summary').click()
    await resize(page, testInfo, 1320)
    await capture(page, testInfo, 'lighter-week')
    await page.emulateMedia({ media: 'print' })
    await resize(page, testInfo, 480)
    await expect(page.locator('.print-sheet .sheet-lighter')).toBeVisible()
    await capture(page, testInfo, 'lighter-week-print')
  } finally {
    await page.request.delete(`/api/v1/lighter-weeks/${week.id}`)
  }
})

// Two days after the last demo workout. The database keeps no trace but a rejected proposal.
test('workout screen', async ({ page }, testInfo) => {
  const day = '2026-12-18'
  await page.clock.setFixedTime(new Date(`${day}T18:20:00Z`))
  await page.route('**/planning/next-workout', (route) => route.continue({ url: `${route.request().url()}?as_of=${day}` }))
  await openNextWorkout(page)
  await page.getByRole('button', { name: 'Accept', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Log set by set' })).toBeVisible()
  const [proposal] = await (await page.request.get('/api/v1/planning/proposals?limit=1')).json() as { id: string }[]
  let workout = ''
  try {
    await page.goto('/#/train')
    const start = page.getByRole('button', { name: 'Start the proposed workout' })
    await expect(start).toBeVisible()
    if (testInfo.project.name === 'desktop') await capture(page, testInfo, 'train')
    await start.click()
    await expect(page.getByRole('button', { name: 'Save set 1', exact: true })).toBeVisible()
    workout = page.url().split('/').at(-1)!
    // Moments of a workout differ, so the clock runs on between the sets.
    for (const [number, rir] of [[1, 'RIR 3'], [2, 'RIR 2']] as const) {
      await page.clock.setFixedTime(new Date(`${day}T18:2${number}:00Z`))
      await page.getByRole('button', { name: rir, exact: true }).click()
      await page.getByRole('button', { name: `Save set ${number}`, exact: true }).click()
      await expect(page.getByRole('button', { name: `Save set ${number + 1}`, exact: true })).not.toHaveAttribute('aria-disabled', 'true')
    }
    await expect(page.getByText(/^Saved on the server/)).toBeVisible()
    await capture(page, testInfo, 'workout-screen')
  } finally {
    if (workout) await page.request.delete(`/api/v1/workouts/${workout}`)
    await page.request.post(`/api/v1/planning/proposals/${proposal.id}/reject`, { data: {} })
  }
})

const ownPlan = `Plan: Three days
Order: A, B, C

A: Bench day
Barbell Bench Press 4x5-8 target 100 by 2027-03-31
Seated Cable Row 3x8-12 target 85 by 2027-03-31
shoulders 3x10-15
triceps 3x10-15

B: Leg day
Barbell Back Squat 4x5-8 target 140
Barbell Romanian Deadlift 3x6-10
calves 3x10-15

C: Pull-up day
Pull-Up 3x6-12
Flat Dumbbell Bench Press 3x8-12
Seated Dumbbell Shoulder Press 3x8-12 start 14
biceps 3x8-12`

test('plan templates', async ({ page }, testInfo) => {
  await page.goto('/#/progression/plan')
  await page.getByRole('button', { name: 'Start from a template' }).click()
  await expect(page.getByRole('heading', { name: 'Full body, 2 workouts' })).toBeVisible()
  if (testInfo.project.name === 'mobile') await scrollTo(page.locator('.plan-template-list'))
  await capture(page, testInfo, 'plan-templates')
})

// The first example of docs/plans/own-plan.md, two days after its module A. Nothing of it stays in the database.
test('own plan', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'mobile', 'The user guide shows these pages on a desktop screen.')
  const read = await (await page.request.post('/api/v1/plans/parse', { data: { text: ownPlan } })).json() as {
    name: string; order: string[]; modules: { label: string; name: string; items: Record<string, unknown>[] }[]
  }
  const fields = ['exercise_id', 'muscle', 'sets', 'rep_min', 'rep_max', 'target_load_kg', 'target_by', 'start_load_kg']
  const created = await page.request.post('/api/v1/plans', { data: {
    name: read.name, order: read.order, activate: true,
    modules: read.modules.map(({ label, name, items }) => ({
      label, name, items: items.map((item) => Object.fromEntries(fields.map((field) => [field, item[field]]))),
    })),
  } })
  expect(created.status()).toBe(201)
  const plan = await created.json() as { id: string }
  let workout = ''
  try {
    const sets = (weight: number, repetitions: number, count: number) => (
      Array.from({ length: count }, () => ({ set_type: 'working', status: 'completed', weight_kg: weight, repetitions, rir: 2 }))
    )
    // On the equipment of the demo, so that the sets go on with its history.
    const latest = async (name: string) => {
      const id = await exerciseId(page, name)
      for (const { id: workoutId } of await (await page.request.get('/api/v1/workouts')).json() as { id: string }[]) {
        const { exercises } = await (await page.request.get(`/api/v1/workouts/${workoutId}`)).json() as { exercises: { exercise_id: string; equipment_id: string | null }[] }
        const found = exercises.find((entry) => entry.exercise_id === id)
        if (found) return { exercise_id: id, equipment_id: found.equipment_id, loading_convention: 'total', execution: 'bilateral' }
      }
      throw new Error(`The demo has no ${name}`)
    }
    const trained = await page.request.post('/api/v1/workouts', { data: {
      title: 'Synthetic · Bench day', performed_on: demoDay, status: 'completed',
      exercises: [
        { ...await latest('Barbell Bench Press'), sets: sets(92.5, 6, 4) },
        { ...await latest('Seated Cable Row'), sets: sets(70, 10, 3) },
      ],
    } })
    expect(trained.status()).toBe(201)
    workout = (await trained.json() as { id: string }).id

    await page.route('**/plans/*/targets', (route) => route.continue({ url: `${route.request().url()}?as_of=2026-12-18` }))
    await page.goto('/#/progression/plan')
    await expect(page.getByRole('heading', { name: 'Change Three days' })).toBeVisible()
    // The page is longer with what is computed after the form.
    await expect(page.locator('.own-hints')).toBeVisible()
    await expect(page.locator('.own-targets')).toContainText('Your recent pace is')
    await expect(page.getByText('Last counted: A on Dec 16, 2026.')).toBeVisible()
    await resize(page, testInfo, await page.evaluate(() => document.documentElement.scrollHeight))
    await capture(page, testInfo, 'my-plan')
    await expect(page.locator('.own-targets')).toContainText('Your recent pace is')
    await capture(page, testInfo, 'plan-targets', page.locator('.own-targets'))
    await page.locator('.own-hints').getByRole('button', { name: 'See the change for abdominals' }).click()
    await resize(page, testInfo, 620)
    await capture(page, testInfo, 'plan-hint')
    await page.keyboard.press('Escape')

    await page.goto('/#/next-workout')
    await page.getByLabel('Workout date').fill('2026-12-18')
    const items = page.getByRole('region', { name: 'Proposed exercises' })
    await expect(items.getByRole('heading', { name: 'B Leg day', level: 2 })).toBeVisible()
    await expect(items).toHaveAttribute('aria-busy', 'false')
    await expect(items).toContainText('Last: A Bench day on Dec 16, 2026')
    await page.getByLabel('Workout date').blur()
    await resize(page, testInfo, 1500)
    await capture(page, testInfo, 'plan-workout')

    // Module C has a start load and an exercise without history.
    await page.getByRole('combobox', { name: 'Module' }).selectOption('C')
    await expect(items.getByRole('heading', { name: 'C Pull-up day', level: 2 })).toBeVisible()
    await expect(items).toHaveAttribute('aria-busy', 'false')
    await page.emulateMedia({ media: 'print' })
    await resize(page, testInfo, 500)
    await expect(page.locator('.print-sheet')).toBeVisible()
    await capture(page, testInfo, 'plan-print')
  } finally {
    if (workout) await page.request.delete(`/api/v1/workouts/${workout}`)
    await page.request.delete(`/api/v1/plans/${plan.id}`)
  }
})

// From the form, so that nothing stays in the database. The first workout is two days after the demo.
test('plan preview', async ({ page }, testInfo) => {
  await page.route('**/plans/preview', (route) => route.continue({ url: `${route.request().url()}?as_of=2026-12-18` }))
  await page.goto('/#/progression/plan')
  await page.getByRole('button', { name: 'Paste text' }).click()
  await page.getByLabel('Text of the plan').fill(ownPlan)
  await page.getByRole('button', { name: 'Fill in the form' }).click()
  await page.getByRole('button', { name: 'Preview 8 weeks', exact: true }).click()
  const panel = page.locator('.plan-preview')
  await expect(panel.getByRole('table').first()).toBeVisible()
  await panel.getByRole('heading', { level: 2 }).blur()
  await resize(page, testInfo, 1400)
  await scrollTo(panel)
  await capture(page, testInfo, 'plan-preview')
  if (testInfo.project.name === 'mobile') return
  await page.emulateMedia({ media: 'print' })
  await capture(page, testInfo, 'plan-preview-print', panel)
})

test('next session', async ({ page }, testInfo) => {
  await resize(page, testInfo, 1500)
  await page.goto('/#/progression')
  const section = page.locator('.target-section').first()
  await expect(section).toBeVisible()
  // Open the explanation of the first target, which also holds the range editor.
  await section.locator('.target-row').first().locator('summary').click()
  if (testInfo.project.name === 'mobile') await scrollTo(section)
  await capture(page, testInfo, 'next-session')
})

test('next session print', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'mobile', 'The printed sheet does not depend on the screen size.')
  await resize(page, testInfo, 1500)
  await page.goto('/#/progression')
  await expect(page.locator('.target-section').first()).toBeVisible()
  await page.emulateMedia({ media: 'print' })
  await expect(page.locator('.print-sheet')).toBeVisible()
  await capture(page, testInfo, 'next-session-print')
})

test('goals', async ({ page }, testInfo) => {
  await resize(page, testInfo, 1400)
  await page.goto('/#/goals')
  const list = page.getByRole('region', { name: 'Your goals' })
  await expect(list.getByRole('listitem')).toHaveCount(4)
  if (testInfo.project.name === 'mobile') await scrollTo(list)
  await capture(page, testInfo, 'goals')
})

test('goal', async ({ page }, testInfo) => {
  await resize(page, testInfo, 1700)
  await page.goto('/#/goals')
  await page.getByRole('link', { name: 'Open the goal for Barbell Bench Press' }).click()
  const summary = page.getByRole('region', { name: 'Where it stands' })
  await expect(summary).toContainText('may be understated or overstated')
  await expect(page.locator('.recharts-line').first()).toBeVisible()
  await scrollTo(testInfo.project.name === 'mobile'
    ? page.getByRole('figure', { name: 'Progress towards the goal for Barbell Bench Press' })
    : summary)
  await capture(page, testInfo, 'goal')
  if (testInfo.project.name === 'desktop') {
    await capture(page, testInfo, 'goal-chart', page.getByRole('figure', { name: 'Progress towards the goal for Barbell Bench Press' }))
  }
})

// Pages of the user guide (docs/USER_GUIDE.md). Desktop only: their layout adds nothing on a phone.
test.describe('user guide', () => {
  test.skip(({ isMobile }) => isMobile, 'The user guide shows these pages on a desktop screen.')

  test('workout result', async ({ page }, testInfo) => {
    await page.route('**/planning/next-workout', (route) => route.continue({ url: `${route.request().url()}?as_of=2026-12-18` }))
    const workouts = await (await page.request.get('/api/v1/workouts')).json() as { id: string; status: string }[]
    await page.goto(`/#/history/saved/${workouts.find((item) => item.status === 'completed')!.id}`)
    const result = page.getByRole('region', { name: 'After this workout', exact: true })
    await expect(result.locator('.next-summary li').first()).toBeVisible()
    await expect(result.getByRole('heading', { name: 'New records' })).toBeVisible()
    await capture(page, testInfo, 'workout-result')
  })

  test('exercise library', async ({ page }, testInfo) => {
    await page.goto('/#/exercises')
    await page.getByRole('searchbox', { name: 'Search exercises' }).fill('row')
    await expect(page.getByRole('heading', { name: 'Seated Cable Row', exact: true })).toBeVisible()
    await capture(page, testInfo, 'exercise-library')
  })

  test('administration', async ({ page }, testInfo) => {
    await resize(page, testInfo, 1300)
    await page.goto('/#/administration')
    await page.getByRole('searchbox', { name: 'Search exercises' }).fill('Barbell Bench Press')
    await page.getByRole('combobox', { name: 'Select an exercise' }).selectOption({ label: 'Barbell Bench Press' })
    await expect(page.getByRole('heading', { name: 'Muscle assignments' })).toBeVisible()
    await capture(page, testInfo, 'administration')
  })

  test('equipment', async ({ page }, testInfo) => {
    await page.goto('/#/equipment')
    await expect(page.getByRole('heading', { name: 'Demo barbell', exact: true })).toBeVisible()
    await capture(page, testInfo, 'equipment')
  })

  test('body measurements', async ({ page }, testInfo) => {
    await page.goto('/#/body')
    await expect(page.getByRole('button', { name: 'Add measurement' })).toBeVisible()
    await expect(page.locator('.loading')).toHaveCount(0)
    await capture(page, testInfo, 'body-measurements')
  })

  test('settings', async ({ page }, testInfo) => {
    await page.goto('/#/settings')
    await expect(page.getByRole('heading', { name: 'All your data in one file', exact: true })).toBeVisible()
    await expect(page.locator('.loading')).toHaveCount(0)
    await resize(page, testInfo, await page.evaluate(() => document.documentElement.scrollHeight))
    await capture(page, testInfo, 'settings')
  })

  // The preview takes the date of the server, so its next workout is dated on the day of the run.
  test('training profile', async ({ page }, testInfo) => {
    await page.goto('/#/settings')
    await page.getByRole('radio', { name: /^Strength/ }).check()
    const use = page.getByRole('button', { name: 'Use Strength' })
    await expect(use).toBeVisible()
    await resize(page, testInfo, await use.evaluate((element) => Math.ceil(element.getBoundingClientRect().bottom + window.scrollY + 32)))
    await page.evaluate(() => window.scrollTo(0, 0))
    await capture(page, testInfo, 'training-profile')
  })
})
