import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page, TestInfo } from '@playwright/test'
import { runLabel, runSlot } from './isolation'

const API = '/api/v1'

/**
 * Goals (V0.4) on the shared test database. Each execution trains in its own year from 2700, on its
 * own bar and under its own workout titles, so its groups are its own. Test 1 uses March, test 2 July
 * and test 3 October.
 * The evidence gate pools every group of the owner, so the tests never assert whether it passes.
 */
function weeks(testInfo: TestInfo, month: number, count: number) {
  const year = 2700 + runSlot(testInfo)
  return Array.from({ length: count }, (_, index) => {
    const date = new Date(Date.UTC(2000, month - 1, 2 + 7 * index))
    date.setUTCFullYear(year)
    return date.toISOString().slice(0, 10)
  })
}

function shift(key: string, days: number) {
  const date = new Date(`${key}T00:00:00Z`)
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

const monthDay = (key: string) => {
  const [year, month, day] = key.split('-').map(Number)
  const date = new Date(2000, month - 1, day)
  date.setFullYear(year)
  return new Intl.DateTimeFormat('en', { dateStyle: 'medium' }).format(date)
}

async function exerciseId(request: APIRequestContext, name: string) {
  const exercises = await (await request.get(`${API}/exercises`, { params: { q: name } })).json() as
    { id: string; canonical_name: string }[]
  return exercises.find((item) => item.canonical_name === name)!.id
}

async function createBar(request: APIRequestContext, name: string) {
  const response = await request.post(`${API}/equipment`, {
    data: { name, equipment_type: 'barbell', loading_convention: 'total', execution: 'bilateral', load_increment_kg: 2.5 },
  })
  expect(response.status(), await response.text()).toBe(201)
  return (await response.json() as { id: string }).id
}

async function trainWeekly(
  request: APIRequestContext, title: string, exercise: string, bar: string, days: string[], loads: number[],
) {
  for (const [index, day] of days.entries()) {
    const response = await request.post(`${API}/workouts`, {
      data: {
        title,
        performed_on: day,
        status: 'completed',
        exercises: [{
          exercise_id: exercise,
          equipment_id: bar,
          loading_convention: 'total',
          execution: 'bilateral',
          sets: [{ set_type: 'working', status: 'completed', weight_kg: loads[index], repetitions: 8, rir: 2 }],
        }],
      },
    })
    expect(response.status(), await response.text()).toBe(201)
  }
}

async function expectNoHorizontalOverflow(page: Page) {
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(page.viewportSize()!.width)
}

test('a goal is created with a live check, forecast, saved and removed', async ({ page }, testInfo) => {
  const label = runLabel(testInfo)
  const barName = `Synthetic goal bar (${label})`
  const bar = await createBar(page.request, barName)
  const bench = await exerciseId(page.request, 'Barbell Bench Press')
  const days = weeks(testInfo, 3, 8)
  await trainWeekly(page.request, `Synthetic goal upper (${label})`, bench, bar, days, days.map((_, index) => 80 + index))
  const reference = days.at(-1)!
  const deadline = shift(reference, 60)

  await page.goto('/#/')
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Goals' }).click()
  await expect(page.getByRole('heading', { name: 'Goals', level: 1 })).toBeVisible()
  await page.getByLabel('Reference date', { exact: true }).fill(reference)
  await page.getByRole('button', { name: 'New goal' }).click()

  const form = page.getByRole('form', { name: 'New goal' })
  await form.getByRole('combobox', { name: 'Exercise', exact: true }).selectOption({ label: 'Barbell Bench Press' })
  await form.getByRole('combobox', { name: 'Group from your history' }).selectOption({ label: `${barName} · Total load · Bilateral` })
  await form.getByLabel('Load (kg, Total load)').fill('110')
  await form.getByLabel('Repetitions', { exact: true }).fill('1')
  await form.getByLabel('Deadline (optional)').fill(deadline)

  // The check runs while the form is filled in: measurable, with the conversion note and the best set.
  const check = form.getByRole('region', { name: 'Check before saving' })
  await expect(check).toContainText('Measurable')
  await expect(check).toContainText('1 rep is outside your current range of 6–10 reps.')
  await expect(check).toContainText('may be understated or overstated')
  await expect(check).toContainText(`Best set that counts: 87 kg × 8 on ${monthDay(reference)}`)
  // The preview and the list name the basis of the level, as the goal page does (review P3-9).
  await expect(check).toContainText('Current level: ')
  await expect(check).toContainText('estimated 1RM (median of the last 3 sessions)')
  await expectNoHorizontalOverflow(page)
  await form.getByRole('button', { name: 'Save goal' }).click()
  await expect(page.getByRole('status').filter({ hasText: 'Goal saved.' })).toBeVisible()

  const row = page.getByRole('region', { name: 'Your goals' }).getByRole('listitem').filter({ hasText: barName })
  await expect(row).toContainText('110 kg × 1 rep')
  await expect(row).toContainText(`by ${monthDay(deadline)}`)
  await expect(row).toContainText('estimated 1RM (median of the last 3 sessions)')
  await row.getByRole('link', { name: 'Open the goal for Barbell Bench Press' }).click()

  await expect(page.getByRole('heading', { name: 'Goal · Barbell Bench Press', level: 1 })).toBeVisible()
  await page.getByLabel('Reference date', { exact: true }).fill(reference)
  const summary = page.getByRole('region', { name: 'Where it stands' })
  await expect(summary).toContainText('Measurable')
  await expect(summary).toContainText('Best measured result')
  await expect(summary).toContainText('Pace of the last 12 weeks')
  await expect(summary).toContainText('estimated 1RM (median of the last 3 sessions)')
  const forecasts = page.getByRole('region', { name: 'Forecasts by date' })
  await expect(forecasts.getByRole('row').filter({ hasText: '(deadline)' })).toContainText(monthDay(deadline))
  await expect(page.getByRole('figure', { name: 'Progress towards the goal for Barbell Bench Press' })).toBeVisible()

  // The chart's data table and the evidence open from the keyboard.
  const tableToggle = page.getByText('Data table')
  await tableToggle.focus()
  await page.keyboard.press('Enter')
  const sessions = page.getByRole('region', { name: 'Sessions and forecasts for Barbell Bench Press' })
  await expect(sessions.getByRole('row')).toHaveCount(9)
  await page.getByText('Evidence from your history').focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('region', { name: 'Evidence by horizon' }).getByRole('row')).toHaveCount(7)
  // The evidence pools only the goal series' confidence class (review P2-5).
  await expect(page.getByText('This goal uses sets of up to 10 reps')).toBeVisible()
  await expectNoHorizontalOverflow(page)

  await page.getByRole('button', { name: 'Save this forecast' }).click()
  await expect(page.getByRole('status').filter({ hasText: 'Forecast saved.' })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Saved forecasts' }))
    .toContainText(`For ${monthDay(reference)} (rules ast-forecast-v2)`)

  await page.getByRole('button', { name: 'Abandon' }).click()
  await expect(page.getByRole('status').filter({ hasText: 'Goal abandoned.' })).toBeVisible()
  await expect(summary).toContainText('Abandoned')
  await page.getByRole('button', { name: 'Delete' }).click()
  // Here the dangerous button comes first, and the keyboard starts at the other one.
  await expect(page.getByRole('dialog', { name: 'Delete' }).getByRole('button', { name: 'Cancel' })).toBeFocused()
  await page.getByRole('dialog', { name: 'Delete' }).getByRole('button', { name: 'Delete' }).click()
  await expect(page.getByRole('heading', { name: 'Goals', level: 1 })).toBeVisible()
  await expect(page.getByRole('status').filter({ hasText: 'Goal deleted.' })).toBeVisible()
})

test('a stalled group says so under All targets and on its goal', async ({ page }, testInfo) => {
  const label = runLabel(testInfo)
  const barName = `Synthetic plateau bar (${label})`
  const title = `Synthetic plateau day (${label})`
  const bar = await createBar(page.request, barName)
  const bench = await exerciseId(page.request, 'Barbell Bench Press')
  const loads = [100, 101, 102, 103, 104, 105, 104, 105, 104, 105, 104, 105, 104, 105]
  const days = weeks(testInfo, 7, loads.length)
  await trainWeekly(page.request, title, bench, bar, days, loads)
  const reference = days.at(-1)!

  await page.goto('/#/progression')
  await page.getByLabel('Reference date', { exact: true }).fill(reference)
  const section = page.getByRole('region', { name: `Targets from ${title}` })
  const row = section.getByRole('listitem').filter({ has: page.getByRole('link', { name: 'Barbell Bench Press' }) })
  const line = `Stagnation: No new best in 8 sessions since ${monthDay(days[5])}`
  await expect(row.locator('.stagnation-line')).toContainText(line)
  await row.getByText('Why this target').focus()
  await page.keyboard.press('Enter')
  await expect(row.getByRole('listitem').filter({ hasText: line })).toBeVisible()
  await expectNoHorizontalOverflow(page)
})

test('a lower estimate is a plain fact on every page', async ({ page }, testInfo) => {
  const label = runLabel(testInfo)
  const barName = `Synthetic lower bar (${label})`
  const title = `Synthetic lower day (${label})`
  const bar = await createBar(page.request, barName)
  const bench = await exerciseId(page.request, 'Barbell Bench Press')
  const loads = [100, 101, 102, 103, 104, 105, 104, 105, 98, 99, 98, 99]
  const days = weeks(testInfo, 10, loads.length)
  await trainWeekly(page.request, title, bench, bar, days, loads)
  const reference = days.at(-1)!
  const response = await page.request.post(`${API}/goals`, {
    data: {
      exercise_id: bench, equipment_id: bar, loading_convention: 'total', execution: 'bilateral',
      goal_type: 'load_for_reps', target_load_kg: 120, target_repetitions: 8,
    },
  })
  expect(response.status(), await response.text()).toBe(201)
  const fact = /Estimate [\d.]+% lower than four weeks ago; sessions usually differ by [\d.]+%\./

  await page.goto('/#/progression')
  await page.getByLabel('Reference date', { exact: true }).fill(reference)
  const target = page.getByRole('region', { name: `Targets from ${title}` }).getByRole('listitem')
    .filter({ has: page.getByRole('link', { name: 'Barbell Bench Press' }) })
  await expect(target.locator('.stagnation-line')).toHaveText(fact)

  // Each page has a date field of its own, so the date waits for the heading of the new page.
  await page.goto('/#/goals')
  await expect(page.getByRole('heading', { name: 'Goals', level: 1, exact: true })).toBeVisible()
  await page.getByLabel('Reference date', { exact: true }).fill(reference)
  const goal = page.getByRole('region', { name: 'Your goals' }).getByRole('listitem').filter({ hasText: barName })
  await expect(goal).toContainText(fact)
  await expect(goal).not.toContainText('Stagnation')
  await goal.getByRole('link', { name: 'Open the goal for Barbell Bench Press' }).click()
  await expect(page.getByRole('heading', { name: 'Goal · Barbell Bench Press', level: 1 })).toBeVisible()
  await page.getByLabel('Reference date', { exact: true }).fill(reference)
  const summary = page.getByRole('region', { name: 'Where it stands' })
  await expect(summary).toContainText('Last four weeks')
  await expect(summary).toContainText(fact)
  await expect(summary).not.toContainText('Stagnation')
  await expectNoHorizontalOverflow(page)
})
