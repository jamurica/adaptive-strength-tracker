import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page } from '@playwright/test'

const API = '/api/v1'
const benchName = 'Barbell Bench Press'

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

async function exerciseId(request: APIRequestContext, name: string) {
  const [exercise] = (await (await request.get(`${API}/exercises`, { params: { q: name } })).json() as
    { id: string; canonical_name: string }[]).filter((item) => item.canonical_name === name)
  return exercise.id
}

const workingSet = (weight: number, reps: number, changes: object = {}) => ({
  set_type: 'working', status: 'completed', weight_kg: weight, repetitions: reps, rir: 0, ...changes,
})

test('plots measured and estimated session bests with a legend and a data table', async ({ page }, testInfo) => {
  // Each project and retry uses its own equipment, so its comparison group starts empty even though
  // all projects share one test database.
  const equipmentName = `Synthetic chart barbell (${testInfo.project.name} ${testInfo.retry + 1})`
  const request = page.request
  const bench = await exerciseId(request, benchName)
  const equipment = await created<{ id: string }>(await request.post(`${API}/equipment`, {
    data: { name: equipmentName, equipment_type: 'barbell', loading_convention: 'total', execution: 'bilateral' },
  }))
  const sessions = [
    ['2026-01-15', [workingSet(80, 9), workingSet(95, 8), workingSet(100, 1)]],
    // The failed set has completed repetitions: it counts as a set but is never a session best.
    ['2026-02-01', [workingSet(90, 5, { rir: null }), workingSet(110, 2, { status: 'failed', rir: null })]],
  ] as const
  for (const [date, sets] of sessions) {
    await created(await request.post(`${API}/workouts`, {
      data: {
        title: `Synthetic chart session (${equipmentName})`,
        performed_on: date,
        status: 'completed',
        exercises: [{
          exercise_id: bench, equipment_id: equipment.id, loading_convention: 'total', execution: 'bilateral', sets,
        }],
      },
    }))
  }

  await page.goto('/')
  await page.getByRole('link', { name: 'Exercise library', exact: true }).click()
  await page.getByLabel('Search exercises', { exact: true }).fill('barbell bench')
  await page.getByRole('link', { name: `Strength chart for ${benchName}`, exact: true }).click()
  await expect(page.getByRole('heading', { name: `Strength chart · ${benchName}`, level: 1 })).toBeVisible()
  await page.getByLabel('Reference date', { exact: true }).fill('2026-02-10')

  const title = `${equipmentName} · Total load · Bilateral`
  const group = page.getByRole('region', { name: title, exact: true })
  const figure = group.getByRole('figure', { name: `Strength over time: ${title}`, exact: true })
  await expect(figure).toBeVisible()
  await expect(figure.locator('figcaption')).toHaveText(
    'Strength chart with 2 sessions from Jan 15, 2026 to Feb 1, 2026. '
    + 'Best load (measured): 2 points, lowest 90 kg, highest 100 kg. '
    // 90 × 5 at no RIR: Epley 105, Brzycki 101.25, mean 103.125.
    + 'Estimated 1RM: 2 points, lowest 103.13 kg, highest 119.13 kg. '
    + 'Estimated 1RM, RIR-adjusted: 1 point, 119.13 kg.',
  )
  const legend = figure.getByRole('list', { name: 'Legend', exact: true })
  await expect(legend.getByRole('listitem')).toHaveText([
    'Measured: best load', 'Estimated: 1RM', 'Estimated: 1RM, RIR-adjusted',
  ])
  await expect(figure.locator('.recharts-line')).toHaveCount(3)
  await expectNoHorizontalOverflow(page)

  // Keyboard: the chart surface takes focus from the keyboard (Shift+Tab from the figure's "Data table"
  // control) with a visible outline. Focus shows the first session, and the arrow keys move between
  // sessions.
  const surface = figure.locator('svg.recharts-surface[tabindex="0"]')
  // The earlier clicks can leave the pointer over the chart, and hover takes precedence over keys.
  await page.mouse.move(0, 0)
  await figure.getByText('Data table', { exact: true }).focus()
  await page.keyboard.press('Shift+Tab')
  await expect(surface).toBeFocused()
  await expect.poll(() => surface.evaluate((element) => getComputedStyle(element).outlineStyle)).toBe('solid')
  const tooltip = figure.locator('.chart-tooltip')
  await expect(tooltip).toContainText('Jan 15, 2026')
  await expect(tooltip).toContainText('Epley 120.33 · Brzycki 117.93 · model divergence 2.4')
  await page.keyboard.press('ArrowRight')
  await expect(tooltip).toContainText('Feb 1, 2026')
  await expect(tooltip).toContainText('90 kg × 5 reps')
  await page.keyboard.press('ArrowLeft')
  await expect(tooltip).toContainText('Jan 15, 2026')

  await figure.getByText('Data table', { exact: true }).click()
  const table = figure.getByRole('region', { name: `Session bests: ${title}`, exact: true })
  const row = (date: string) => table.getByRole('row').filter({ has: page.getByRole('rowheader', { name: date, exact: true }) })
  await expect(row('Jan 15, 2026')).toContainText('100 kg')
  await expect(row('Jan 15, 2026')).toContainText('from 95 kg × 8 effective reps')
  await expect(row('Jan 15, 2026')).toContainText('Epley 120.33 · Brzycki 117.93 · model divergence 2.4')
  await expect(row('Jan 15, 2026').getByRole('cell').first()).toHaveText('3')
  // The failed 110 kg set is not used for session bests: 1 set, no 110 kg load or estimate.
  await expect(row('Feb 1, 2026').getByRole('cell').first()).toHaveText('1')
  await expect(row('Feb 1, 2026')).toContainText('90 kg × 5 reps')
  await expect(row('Feb 1, 2026')).not.toContainText('110 kg')
  await expectNoHorizontalOverflow(page)

  await page.getByRole('link', { name: 'Records', exact: true }).click()
  await expect(page.getByRole('heading', { name: `Records · ${benchName}`, level: 1 })).toBeVisible()
  await page.getByRole('link', { name: 'Strength chart', exact: true }).click()
  await expect(page.getByRole('heading', { name: `Strength chart · ${benchName}`, level: 1 })).toBeVisible()
})

/**
 * Totals and muscles cover all training, and all projects share one test database. Each project and
 * retry therefore trains in its own non-leap year, which no other test uses.
 *
 * Period A (28 days): bench 3 × 100 kg × 5 on day 7 and day 14 of January.
 * Period B (28 days): bench 3 × 105 kg × 5 and squat 2 × 100 kg × 5 on Feb 4; bench 3 × 105 kg × 5
 * plus a failed set of 110 kg × 2 on Feb 11. The failed set counts toward volume, never as a best.
 */
async function seedPeriods(page: Page, year: number, suffix: string) {
  const request = page.request
  const [bench, squat] = [await exerciseId(request, benchName), await exerciseId(request, 'Barbell Back Squat')]
  const equipment = await created<{ id: string }>(await request.post(`${API}/equipment`, {
    data: { name: `Synthetic period barbell (${suffix})`, equipment_type: 'barbell', loading_convention: 'total', execution: 'bilateral' },
  }))
  const entry = (exercise: string, sets: object[]) => ({
    exercise_id: exercise, equipment_id: equipment.id, loading_convention: 'total', execution: 'bilateral', sets,
  })
  const three = (weight: number) => [workingSet(weight, 5), workingSet(weight, 5), workingSet(weight, 5)]
  const workouts = [
    [`${year}-01-07`, [entry(bench, three(100))]],
    [`${year}-01-14`, [entry(bench, three(100))]],
    [`${year}-02-04`, [entry(bench, three(105)), entry(squat, [workingSet(100, 5), workingSet(100, 5)])]],
    [`${year}-02-11`, [entry(bench, [...three(105), workingSet(110, 2, { status: 'failed', rir: null })])]],
  ] as const
  for (const [date, exercises] of workouts) {
    await created(await request.post(`${API}/workouts`, {
      data: { title: `Synthetic period session (${suffix})`, performed_on: date, status: 'completed', exercises },
    }))
  }
  return `Synthetic period barbell (${suffix})`
}

function periodYear(testInfo: { project: { name: string }; retry: number }, first = 2021) {
  return first - (testInfo.project.name === 'mobile' ? 2 : 0) - 4 * testInfo.retry
}

test('compares two periods: totals always, bests only with enough sessions', async ({ page }, testInfo) => {
  const year = periodYear(testInfo)
  const equipmentName = await seedPeriods(page, year, `${testInfo.project.name} ${testInfo.retry + 1}`)

  await page.goto('/')
  await page.getByRole('link', { name: 'Analytics', exact: true }).click()
  await page.getByRole('navigation', { name: 'Analytics views' }).getByRole('link', { name: 'Period comparison' }).click()
  await expect(page.getByRole('heading', { name: 'Period comparison', level: 1 })).toBeVisible()
  await page.getByRole('combobox', { name: 'Periods', exact: true }).selectOption('custom')
  await page.getByLabel('Period A from', { exact: true }).fill(`${year}-01-05`)
  await page.getByLabel('Period A through', { exact: true }).fill(`${year}-02-01`)
  await page.getByLabel('Period B from', { exact: true }).fill(`${year}-02-02`)
  await page.getByLabel('Period B through', { exact: true }).fill(`${year}-03-01`)
  await expect(page.getByText(/no significance test, and a difference does not show its cause/)).toBeVisible()

  const table = (name: string) => page.getByRole('region', { name: `Period comparison: ${name}`, exact: true })
  const row = (name: string, label: string) => table(name).getByRole('row').filter({
    has: page.getByRole('rowheader', { name: label, exact: true }),
  })
  const cells = (name: string, label: string) => row(name, label).getByRole('cell')

  // All training: 2 sessions in each period; 6 sets in A and 3 + 2 + 4 = 9 in B, over 4 weeks each.
  await expect(cells('All training', 'Sessions per week')).toHaveText(['0.5 (n = 2)', '0.5 (n = 2)', '0'])
  await expect(cells('All training', 'Counted sets per week')).toHaveText(['1.5 (n = 2)', '2.25 (n = 2)', '+0.75'])

  const bench = `${benchName} · ${equipmentName} · Total load · Bilateral`
  await expect(cells(bench, 'Counted sets per week')).toHaveText(['1.5 (n = 2)', '1.75 (n = 2)', '+0.25'])
  // A: 6 × 500 kg / 4 weeks. B: (6 × 525 + 220) kg / 4 weeks.
  await expect(cells(bench, 'Volume load per week')).toHaveText(['750 kg (n = 2)', '842.5 kg (n = 2)', '+92.5 kg'])
  await expect(cells(bench, 'Best load (measured)')).toHaveText(['100 kg (n = 2)', '105 kg (n = 2)', '+5 kg'])
  // 100 × 5: Epley 116.67, Brzycki 112.5 → 114.58. 105 × 5: Epley 122.5, Brzycki 118.13 → 120.31.
  await expect(cells(bench, 'Best estimated 1RM')).toHaveText(['114.58 kg (n = 2)', '120.31 kg (n = 2)', '+5.73 kg'])

  // The squat was trained in one session of B only. Its totals still compare (ast-training-v2):
  // 2 sets and 2 × 500 kg over 4 weeks. A best from one session is not compared.
  const squat = `Barbell Back Squat · ${equipmentName} · Total load · Bilateral`
  await expect(cells(squat, 'Counted sets per week')).toHaveText(['0 (n = 0)', '0.5 (n = 1)', '+0.5'])
  await expect(cells(squat, 'Volume load per week')).toHaveText(['0 kg (n = 0)', '250 kg (n = 1)', '+250 kg'])
  await expect(cells(squat, 'Best load (measured)')).toHaveText(['— (n = 0)', '100 kg (n = 1)', 'Insufficient data'])

  const muscles = table('Muscles').getByRole('row')
  await expect(muscles.filter({ has: page.getByRole('rowheader', { name: 'Pectorals', exact: true }) }).getByRole('cell'))
    .toHaveText(['1.5 (n = 2)', '1.75 (n = 2)', '+0.25', '1.5 (n = 2)', '1.75 (n = 2)', '+0.25'])
  await expect(muscles.filter({ has: page.getByRole('rowheader', { name: 'Quadriceps', exact: true }) }).getByRole('cell').nth(2))
    .toHaveText('+0.5')
  await expectNoHorizontalOverflow(page)
})

test('shows weekly muscle volume and volume load per comparison group', async ({ page }, testInfo) => {
  // Years of its own, apart from the comparison test's.
  const year = periodYear(testInfo, 2035)
  const equipmentName = await seedPeriods(page, year, `volume ${testInfo.project.name} ${testInfo.retry + 1}`)
  await page.goto('/#/analytics/volume')
  await expect(page.getByRole('heading', { name: 'Muscle volume', level: 1 })).toBeVisible()
  await expect(page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Analytics' }))
    .toHaveAttribute('aria-current', 'page')
  // Feb 12 is a Monday to Saturday in 2035, 2033, 2031 and 2029.
  await page.getByLabel('Reference date', { exact: true }).fill(`${year}-02-12`)

  const table = page.getByRole('region', { name: 'Direct sets per muscle and week', exact: true })
  const row = (name: string) => table.getByRole('row').filter({ has: page.getByRole('rowheader', { name, exact: true }) })
  // The reference date is a weekday, so its week is in progress.
  await expect(table.getByText('in progress', { exact: true })).toBeVisible()
  // Bench 6 sets in A and 7 in B (including the failed set); squat 2 sets, primary for quadriceps.
  await expect(row('Pectorals').getByRole('cell').last()).toHaveText('13')
  await expect(row('Quadriceps').getByRole('cell').last()).toHaveText('2')
  await expectNoHorizontalOverflow(page)

  await page.getByRole('group', { name: 'Count', exact: true }).getByRole('button', { name: 'Weighted sets' }).click()
  const weighted = page.getByRole('region', { name: 'Weighted sets per muscle and week', exact: true })
  const pectorals = weighted.getByRole('row').filter({ has: page.getByRole('rowheader', { name: 'Pectorals', exact: true }) })
  // Primary weight 1.0, so weighted sets equal direct sets here.
  await expect(pectorals.getByRole('cell').last()).toHaveText('13')

  await pectorals.getByRole('button', { name: 'Pectorals', exact: true }).click()
  await expect(pectorals.getByRole('button', { name: 'Pectorals', exact: true })).toHaveAttribute('aria-pressed', 'true')
  const detail = page.getByRole('region', { name: 'Pectorals by week', exact: true })
  await expect(detail.getByRole('figure', { name: 'Weighted sets per week: Pectorals', exact: true })).toBeVisible()
  const loads = detail.getByRole('region', { name: 'Volume load per comparison group: Pectorals', exact: true })
  // Bench only: A 6 × 500 kg, B 6 × 525 kg + 220 kg = 6,370 kg. The squat does not train the pectorals.
  const benchRow = loads.getByRole('row').filter({ hasText: equipmentName })
  await expect(benchRow.getByRole('cell').last()).toHaveText('6,370 kg')
  await expect(loads).not.toContainText('Barbell Back Squat')
  await detail.getByText('Data table', { exact: true }).click()
  await expectNoHorizontalOverflow(page)
})
