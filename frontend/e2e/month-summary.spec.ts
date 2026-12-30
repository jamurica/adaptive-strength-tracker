import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page } from '@playwright/test'
import { ownExercise, runSlot } from './isolation'

const API = '/api/v1'

async function expectNoHorizontalOverflow(page: Page) {
  const viewport = page.viewportSize()
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(viewport!.width)
}

async function train(request: APIRequestContext, exercise: string, day: string, weight: number) {
  const response = await request.post(`${API}/workouts`, {
    data: {
      title: 'Synthetic month', performed_on: day, status: 'completed', readiness: { sleep_hours: 7, energy: 4 },
      exercises: [{
        exercise_id: exercise, loading_convention: 'total', execution: 'bilateral',
        sets: Array.from({ length: 3 }, () => ({ set_type: 'working', status: 'completed', weight_kg: weight, repetitions: 8, rir: 2 })),
      }],
    },
  })
  expect(response.status()).toBe(201)
  return (await response.json() as { id: string }).id
}

const row = (page: Page, table: string, name: string) =>
  page.getByRole('region', { name: `${table}, all values`, exact: true }).getByRole('row').filter({ has: page.getByRole('rowheader', { name, exact: true }) })

test('opens from the dashboard and the history, and says that the present month is not over', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Month summary', exact: true }).click()
  await expect(page.getByRole('heading', { name: /^Month summary · \w+ \d{4}$/, level: 1 })).toBeVisible()
  await page.goto('/#/history')
  await page.getByRole('link', { name: 'Month summary', exact: true }).click()
  await expect(page.getByRole('heading', { name: /^Month summary · \w+ \d{4}$/, level: 1 })).toBeVisible()
  // The month after the last finished one is the present one, and nothing comes after it.
  await page.locator('.page-heading .actions a').last().click()
  await expect(page.getByRole('heading', { name: / so far$/, level: 1 })).toBeVisible()
  await expect(page.getByRole('columnheader', { name: 'Change', exact: true })).toHaveCount(0)
  await expectNoHorizontalOverflow(page)
})

test('shows a month beside the one before it, over the turn of a year', async ({ page }, testInfo) => {
  const year = 1870 + runSlot(testInfo)
  const { id, name } = await ownExercise(page.request, testInfo, 'month press')
  const workouts: string[] = []
  try {
    for (const [day, weight] of [[`${year}-12-10`, 60], [`${year}-12-17`, 62.5], [`${year + 1}-01-08`, 65]] as const) {
      workouts.push(await train(page.request, id, day, weight))
    }
    await page.goto(`/#/history/month/${year + 1}-01`)
    await expect(page.getByRole('heading', { name: `Month summary · January ${year + 1}`, exact: true })).toBeVisible()
    await expect(row(page, 'Training', 'Workouts').getByRole('cell')).toHaveText(['1', '2', '-1'])
    await expect(row(page, 'Training', 'Counted sets').getByRole('cell')).toHaveText(['3', '6', '-3'])
    await expect(row(page, 'How much is recorded', 'Workouts with sleep').getByRole('cell')).toHaveText(['1 of 1', '2 of 2'])
    await expect(row(page, 'How much is recorded', 'Workouts with soreness').getByRole('cell')).toHaveText(['0 of 1', '0 of 2'])
    const records = page.getByRole('region', { name: 'New records', exact: true })
    await expect(records.getByRole('link', { name, exact: true })).toBeVisible()
    await expect(records).toContainText(`Heaviest load: 65 kg, before 62.5 kg on Dec 17, ${year}`)
    await expect(page.getByRole('region', { name: 'Estimated 1RM: largest changes', exact: true })).toContainText('No change beyond the usual spread.')
    await expectNoHorizontalOverflow(page)

    await page.getByRole('link', { name: `December ${year}`, exact: true }).click()
    await expect(page.getByRole('heading', { name: `Month summary · December ${year}`, exact: true })).toBeVisible()
    await expect(page.getByText(/^No changes are shown, because November \d+ has no workout\.$/)).toBeVisible()
    await expect(page.getByRole('columnheader', { name: 'Change', exact: true })).toHaveCount(0)
    await page.getByRole('combobox', { name: 'Month', exact: true }).selectOption(`${year + 1}-02`)
    await expect(page.getByText(`No workout in February ${year + 1}.`, { exact: true })).toBeVisible()
  } finally {
    for (const workout of workouts) await page.request.delete(`${API}/workouts/${workout}`)
  }
})

/** Every part of the page at its longest: 21 muscles, 30 exercises with records, all kinds of cardio, a long plan. */
function fullMonth(names = { exercise: 'Single-Arm Synthetic Machine Press', equipment: 'Synthetic station number' }) {
  const group = (index: number) => ({
    exercise_id: `00000000-0000-4000-8000-${String(index).padStart(12, '0')}`, equipment_id: null,
    exercise_name: `${names.exercise} ${index}`, equipment_name: `${names.equipment} ${index}`,
    loading_convention: 'per_side', execution: 'unilateral', load_basis: 'recorded',
  })
  const previous = { value: 112.5, performed_on: '2026-11-20', body_mass_kg: null }
  const record = (metric: string, repetitions: number | null) => ({
    metric, kind: 'measured', unit: 'kg', at_weight_kg: null, at_repetitions: repetitions, value: repetitions ? 100 + repetitions : 117.5,
    performed_on: '2026-12-10', previous, improvement: 5, improvement_from_body_mass_only: false, holders: [],
  })
  const point = { kind: 'estimated', value_kg: 118.13, performed_on: '2026-12-10', workout_id: '', set_id: '', recorded_weight_kg: 100, repetitions: 5, body_mass_kg: null, estimate: null }
  const difference = { value: 12.38, status: 'ok' }
  const cardio = { entries: 12, duration_s: 36_930, distance_m: 123_450, without_duration: 2, without_distance: 3 }
  const recorded = { working_sets: 250, with_rir: 200, workouts: 22, sleep: 20, energy: 20, soreness: 20, complete: 20 }
  const count = { previous: 20, current: 22, difference }
  const week = { id: 'week', starts_on: '2026-12-07', ends_on: '2026-12-13', state: 'past', workouts: 3, can_end: false, keeps_today: false }
  return {
    month: '2026-12', latest_month: '2027-01', first_month: '2026-11', finished: true, comparable: true, log_starts_on: '2026-11-03',
    previous: { start: '2026-11-01', end: '2026-11-30', days: 30 }, current: { start: '2026-12-01', end: '2026-12-31', days: 31 },
    model: { version: 'ast-training-v2' }, strength_model: { version: 'ast-strength-v1' },
    workouts: count, weeks: count, sets: count, unassigned_sets: 3,
    muscles: Array.from({ length: 21 }, (_, index) => ({
      muscle: `muscle-${index}`, name: `Synthetic muscle ${index}`, previous_direct_sets: 20, current_direct_sets: 22,
      previous_weighted_sets: 30.5, current_weighted_sets: 33.5, difference,
    })),
    records: Array.from({ length: 30 }, (_, index) => ({
      group: group(index), records: [record('weight', null), record('weight_at_reps', 5), record('weight_at_reps', 8)],
    })),
    estimates: {
      changes: Array.from({ length: 9 }, (_, index) => ({
        group: group(index), previous: point, previous_sessions: 4, current: point, current_sessions: 5, difference, change_pct: 11.7, spread_pct: 3.4,
      })),
      within_spread: 9, body_mass_only: 2, few_sessions: 5, spread_unknown: 5,
    },
    cardio: ['pool', 'run', 'treadmill', 'bike', 'elliptical', 'other'].map((kind) => ({ kind, previous: cardio, current: cardio })),
    plan: {
      plan_name: 'Synthetic plan with a long name', created_on: '2026-10-05', outside: 2, unclear: 1,
      modules: ['A', 'B', 'C', 'D', 'E', 'F'].map((label) => ({ label, name: 'Synthetic push day', previous: 3, current: 4 })),
    },
    lighter_weeks: [week], previous_lighter_weeks: [{ ...week, id: 'before', starts_on: '2026-11-02', ends_on: '2026-11-08' }],
    recorded, previous_recorded: recorded,
  }
}

const longNames = {
  exercise: 'Single-Arm Half-Kneeling Synthetic Press With Rotation And A Long Name',
  equipment: 'Very long name of the synthetic converging incline press station by the window',
}

for (const [part, month] of [['every part is full', fullMonth()], ['the names are long', fullMonth(longNames)]] as const) {
  test(`prints on one page of A4, also when ${part}`, async ({ page, browserName }) => {
    test.skip(browserName !== 'chromium', 'Only Chromium makes a PDF.')
    await page.route('**/api/v1/analytics/month?*', (route) => route.fulfill({ json: month }))
    await page.goto('/#/history/month/2026-12')
    await expect(page.getByRole('heading', { name: 'Month summary · December 2026', exact: true })).toBeVisible()
    await expectNoHorizontalOverflow(page)
    await page.getByText('2 more records', { exact: true }).first().click()
    await page.emulateMedia({ media: 'print' })
    await expect(page.getByText('20 more exercises with records on the page in AST.', { exact: true })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Print', exact: true })).toBeHidden()
    await expect(page.getByRole('navigation')).toBeHidden()
    // A height of the window here is an empty second page in Firefox, which no test can print.
    await expect(page.locator('.app-shell')).toHaveCSS('min-height', '0px')
    const pdf = (await page.pdf({ preferCSSPageSize: true })).toString('latin1')
    expect(pdf.match(/\/Type\s*\/Page\b/g)).toHaveLength(1)
    expect(pdf).toMatch(/\/MediaBox\s*\[0 0 59[45][.\d]* 84[12][.\d]*\]/)
  })
}

test('shows the plan alone in the month in which it was made', async ({ page }) => {
  const month = fullMonth()
  const plan = { ...month.plan, created_on: '2026-12-08', modules: month.plan.modules.map((item) => ({ ...item, previous: null })) }
  await page.route('**/api/v1/analytics/month?*', (route) => route.fulfill({ json: { ...month, plan } }))
  await page.goto('/#/history/month/2026-12')
  const section = page.getByRole('region', { name: 'Modules of the plan', exact: true })
  await expect(section).toContainText('By the plan that is on now, Synthetic plan with a long name.')
  await expect(section).toContainText('The plan is from Dec 8, 2026. Workouts logged before that do not count in it.')
  await expect(section.getByRole('columnheader')).toHaveText(['Module', 'December 2026'])
  await expect(row(page, 'Modules of the plan', 'A · Synthetic push day').getByRole('cell')).toHaveText(['4'])
})

test('keeps the focus on the button or the choice that changed the month', async ({ page }) => {
  // A log from November 2026 to January 2027, which is the present month.
  await page.route('**/api/v1/analytics/month?*', (route) => {
    const month = new URL(route.request().url()).searchParams.get('month') ?? '2026-12'
    return route.fulfill({ json: { ...fullMonth(), month, finished: month < '2027-01' } })
  })
  const month = (name: string) => page.getByRole('link', { name, exact: true })
  const press = async (title: string) => {
    await page.keyboard.press('Enter')
    await expect(page.getByRole('heading', { name: `Month summary · ${title}`, exact: true })).toBeVisible()
  }
  await page.goto('/#/history/month/2027-01')
  await month('December 2026').focus()
  await press('December 2026')
  await expect(month('November 2026')).toBeFocused()
  // Nothing comes before the first month, so the button beside takes over.
  await press('November 2026')
  await expect(month('October 2026')).toHaveCount(0)
  await expect(month('December 2026')).toBeFocused()
  await press('December 2026')
  await expect(month('January 2027')).toBeFocused()
  // The same at the present month.
  await press('January 2027 so far')
  await expect(month('February 2027')).toHaveCount(0)
  await expect(month('December 2026')).toBeFocused()

  const choice = page.getByRole('combobox', { name: 'Month', exact: true })
  await choice.focus()
  await choice.selectOption('2026-11')
  await expect(page.getByRole('heading', { name: 'Month summary · November 2026', exact: true })).toBeVisible()
  await expect(choice).toBeFocused()
})
