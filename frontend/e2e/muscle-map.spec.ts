import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page, TestInfo } from '@playwright/test'
import { runLabel, runSlot } from './isolation'

const API = '/api/v1'

async function exerciseId(request: APIRequestContext, name: string) {
  const exercises = await (await request.get(`${API}/exercises`, { params: { q: name } })).json() as
    { id: string; canonical_name: string }[]
  return exercises.find((item) => item.canonical_name === name)!.id
}

const dayKey = (date: Date) => date.toISOString().slice(0, 10)

/**
 * The map covers all training in the shared test database, so each execution trains in its own even
 * year from 2036 and each test in its own month (3, 6 and 9). No other test uses these years. The reference date is
 * a Thursday.
 *
 * Tuesday before it: bench press 12 sets (6 at RIR 2, 2 at RIR 5, 4 without RIR), overhead press 4 sets.
 * Two weeks earlier: bench press 4 sets.
 */
async function seedMap(page: Page, testInfo: TestInfo, month: number) {
  const year = 2036 + 2 * runSlot(testInfo)
  const reference = new Date(Date.UTC(year, month - 1, 18))
  while (reference.getUTCDay() !== 4) reference.setUTCDate(reference.getUTCDate() + 1)
  const before = (days: number) => dayKey(new Date(reference.getTime() - days * 86_400_000))
  const request = page.request
  const bench = await exerciseId(request, 'Barbell Bench Press')
  const press = await exerciseId(request, 'Barbell Overhead Press')
  const sets = (rirs: (number | null)[]) => rirs.map((rir) => (
    { set_type: 'working', status: 'completed', weight_kg: 50, repetitions: 8, rir }
  ))
  const entry = (id: string, rirs: (number | null)[]) => (
    { exercise_id: id, loading_convention: 'total', execution: 'bilateral', sets: sets(rirs) }
  )
  const workouts = [
    [before(2), [entry(bench, [2, 2, 2, 2, 2, 2, 5, 5, null, null, null, null]), entry(press, [1, 1, 1, 1])]],
    [before(16), [entry(bench, [2, 2, 2, 2])]],
  ] as const
  for (const [date, exercises] of workouts) {
    const response = await request.post(`${API}/workouts`, {
      data: { title: `Synthetic map session (${runLabel(testInfo)})`, performed_on: date, status: 'completed', exercises },
    })
    expect(response.status(), await response.text()).toBe(201)
  }
  return dayKey(reference)
}

async function openMap(page: Page, reference: string) {
  await page.goto('/#/analytics/volume')
  await page.getByRole('navigation', { name: 'Analytics views' }).getByRole('link', { name: 'Muscle map' }).click()
  await expect(page.getByRole('heading', { name: 'Muscle map', level: 1 })).toBeVisible()
  await page.getByLabel('Reference date', { exact: true }).fill(reference)
}

async function expectNoHorizontalOverflow(page: Page) {
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(page.viewportSize()!.width)
}

test('shows the weekly sets of each region on the figure, in the details and in the table', async ({ page }, testInfo) => {
  await openMap(page, await seedMap(page, testInfo, 3))
  const front = page.getByRole('group', { name: 'Body regions, front view', exact: true })
  const back = page.getByRole('group', { name: 'Body regions, back view', exact: true })
  const table = page.getByRole('region', { name: 'Weighted sets per body region', exact: true })
  const cells = (name: string) => table.getByRole('row')
    .filter({ has: page.getByRole('rowheader', { name, exact: true }) }).getByRole('cell')

  // The last 7 days are the default.
  await expect(page.getByRole('combobox', { name: 'Period', exact: true })).toHaveValue('7')
  const chest = front.getByRole('button', { name: 'Chest: 12 weighted sets per week, moderate', exact: true })
  await expect(chest).toHaveAttribute('data-level', 'moderate')
  // Overhead press 4 × 1.0 (its largest deltoid weight) and bench 12 × 0.5, not a sum over deltoid heads.
  const shoulders = 'Shoulders: 10 weighted sets per week, moderate'
  await expect(front.getByRole('button', { name: shoulders, exact: true })).toBeVisible()
  await expect(back.getByRole('button', { name: shoulders, exact: true })).toBeVisible()
  await expect(back.getByRole('button', { name: 'Triceps: 10 weighted sets per week, moderate', exact: true })).toBeVisible()
  await expect(back.getByRole('button', { name: 'Calves: 0 weighted sets per week, none', exact: true }))
    .toHaveAttribute('data-level', 'none')
  await expect(page.getByText('They do not show overtraining, fatigue or recovery.')).toBeVisible()

  // Table twin: per week, level, counted sets, the split by RIR and sessions, for all 15 regions.
  await expect(table.getByRole('row')).toHaveCount(16)
  await expect(cells('Chest')).toHaveText(['12', 'Moderate', '12', '6', '2', '4', '1'])
  await expect(cells('Shoulders')).toHaveText(['10', 'Moderate', '16', '10', '2', '4', '1'])
  await expect(cells('Calves')).toHaveText(['0', 'None', '0', '0', '0', '0', '0'])

  // A click on one shoulder: the middle of the region's box is the neck.
  await front.getByRole('button', { name: shoulders, exact: true }).locator('path').first().click()
  const detail = page.getByRole('region', { name: 'Region details: Shoulders', exact: true })
  const exercises = detail.getByRole('region', { name: 'Exercises: Shoulders', exact: true }).getByRole('row')
  // Over 7 days a sum is a week's sum, so the columns carry no period.
  await expect(exercises.first().getByRole('columnheader')).toHaveText(['Exercise', 'Counted sets', 'Weighted sets'])
  await expect(exercises.nth(1)).toHaveText(/Barbell Bench Press\s*12\s*6/)
  await expect(exercises.nth(2)).toHaveText(/Barbell Overhead Press\s*4\s*4/)
  await expect(detail.getByRole('region', { name: 'Muscles: Shoulders', exact: true }).getByRole('row')).toHaveCount(5)
  await expect(table.getByRole('button', { name: 'Shoulders', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await expectNoHorizontalOverflow(page)

  // The table selects regions too, and the figure follows.
  await table.getByRole('button', { name: 'Chest', exact: true }).click()
  await expect(chest).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('region', { name: 'Region details: Chest', exact: true })).toBeVisible()

  await page.getByRole('combobox', { name: 'Period', exact: true }).selectOption('week')
  await expect(page.getByText('Week in progress: sets done so far')).toBeVisible()
  await expect(cells('Chest').first()).toHaveText('12')
  // 28 days: 16 sets over 4 weeks. Every sum says that it covers 28 days, next to the values per week.
  await page.getByRole('combobox', { name: 'Period', exact: true }).selectOption('28')
  await expect(page.getByText('Values are averages per week over 4 weeks.')).toBeVisible()
  await expect(cells('Chest')).toHaveText(['4', 'Low', '16', '16', '10', '2', '4', '2'])
  await expect(table.getByRole('columnheader')).toHaveText([
    'Region', 'Weighted sets per week', 'Level', 'Weighted sets in 28 days', 'Counted sets in 28 days',
    'RIR 4 or less', 'RIR over 4', 'RIR not recorded', 'Sessions in 28 days',
  ])
  const chestDetail = page.getByRole('region', { name: 'Region details: Chest', exact: true })
  await expect(chestDetail.getByRole('term')).toHaveText([
    'Weighted sets per week', 'Weighted sets in 28 days', 'Level', 'Counted sets in 28 days',
    'RIR 4 or less', 'RIR over 4', 'RIR not recorded',
  ])
  await expect(chestDetail.getByRole('region', { name: 'Exercises: Chest', exact: true }).getByRole('columnheader'))
    .toHaveText(['Exercise', 'Counted sets in 28 days', 'Weighted sets in 28 days'])
  await expect(chestDetail.getByRole('region', { name: 'Muscles: Chest', exact: true }).getByRole('columnheader'))
    .toHaveText(['Muscle', 'Direct sets in 28 days', 'Weighted sets in 28 days'])
  // As in the strength chart test: a pointer left over another region would replace the focused
  // region's tooltip once focus scrolls the page, so it moves off the figure first.
  await page.mouse.move(0, 0)
  await front.getByRole('button', { name: 'Chest: 4 weighted sets per week, low', exact: true }).focus()
  const tooltip = page.getByRole('tooltip')
  await expect(tooltip.getByRole('list', { name: 'Weighted sets in 28 days by exercise', exact: true }))
    .toHaveText('Barbell Bench Press: 16')
  await expectNoHorizontalOverflow(page)
})

test('works with the keyboard alone', async ({ page }, testInfo) => {
  await openMap(page, await seedMap(page, testInfo, 6))
  const front = page.getByRole('group', { name: 'Body regions, front view', exact: true })
  await expect(front).toBeVisible()
  await page.mouse.move(0, 0)
  await page.getByLabel('Reference date', { exact: true }).focus()
  // The date field has several inner stops, so tab until the first region has focus.
  const focused = page.locator('.body-region:focus')
  await expect(async () => {
    await page.keyboard.press('Tab')
    await expect(focused).toHaveCount(1, { timeout: 100 })
  }).toPass()
  await expect(focused).toHaveAttribute('data-region', 'traps_neck')
  const outline = () => focused.evaluate((element) => getComputedStyle(element).strokeWidth)
  await expect.poll(outline).toBe('3px')

  await page.keyboard.press('Tab')
  await page.keyboard.press('Tab')
  await expect(focused).toHaveAttribute('data-region', 'chest')
  const tooltip = page.getByRole('tooltip')
  await expect(tooltip).toContainText('Chest')
  await expect(tooltip).toBeInViewport({ ratio: 1 })
  await expect(tooltip).toContainText('RIR 4 or less6')
  await expect(tooltip).toContainText('RIR not recorded4')
  await expect(tooltip).toContainText('Barbell Bench Press: 12')
  await expect(focused).toHaveAttribute('aria-describedby', (await tooltip.getAttribute('id'))!)
  await page.keyboard.press('Escape')
  await expect(tooltip).toHaveCount(0)

  await page.keyboard.press('Enter')
  await expect(page.getByRole('region', { name: 'Region details: Chest', exact: true })).toBeVisible()
  await page.keyboard.press('Tab')
  await page.keyboard.press('Space')
  await expect(page.getByRole('region', { name: 'Region details: Biceps', exact: true })).toBeVisible()

  // Low on the figure, the tooltip moves above the region and stays in the window.
  await page.locator('.body-region[data-region="calves"]').focus()
  await expect(tooltip).toContainText('Calves')
  await expect(tooltip).toBeInViewport({ ratio: 1 })
})

test('keeps the tooltip while the pointer is on it', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'mobile', 'Hovering needs a mouse pointer.')
  await openMap(page, await seedMap(page, testInfo, 9))
  const chest = page.getByRole('group', { name: 'Body regions, front view', exact: true })
    .getByRole('button', { name: 'Chest: 12 weighted sets per week, moderate', exact: true })
  const tooltip = page.getByRole('tooltip')
  await chest.locator('path').first().hover()
  await expect(tooltip).toContainText('Barbell Bench Press: 12')

  // Over the gap between region and tooltip, then onto it, and longer than the grace time.
  const target = (await tooltip.boundingBox())!
  await page.mouse.move(target.x + target.width / 2, target.y + 24, { steps: 8 })
  await page.waitForTimeout(600)
  await expect(tooltip).toContainText('Barbell Bench Press: 12')

  await page.mouse.move(0, 0)
  await expect(tooltip).toHaveCount(0)
})
