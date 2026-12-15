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

  await figure.getByText('Data table', { exact: true }).click()
  const table = figure.getByRole('region', { name: `Session bests: ${title}`, exact: true })
  const row = (date: string) => table.getByRole('row').filter({ has: page.getByRole('rowheader', { name: date, exact: true }) })
  await expect(row('Jan 15, 2026')).toContainText('100 kg')
  await expect(row('Jan 15, 2026')).toContainText('from 95 kg × 8 effective reps')
  await expect(row('Jan 15, 2026')).toContainText('Epley 120.33 · Brzycki 117.93 · model divergence 2.4')
  // The failed 110 kg set counts toward the 2 sets but gives no best load or estimate.
  await expect(row('Feb 1, 2026')).toContainText('2')
  await expect(row('Feb 1, 2026')).toContainText('90 kg × 5 reps')
  await expect(row('Feb 1, 2026')).not.toContainText('110 kg')
  await expectNoHorizontalOverflow(page)

  await page.getByRole('link', { name: 'Records', exact: true }).click()
  await expect(page.getByRole('heading', { name: `Records · ${benchName}`, level: 1 })).toBeVisible()
  await page.getByRole('link', { name: 'Strength chart', exact: true }).click()
  await expect(page.getByRole('heading', { name: `Strength chart · ${benchName}`, level: 1 })).toBeVisible()
})
