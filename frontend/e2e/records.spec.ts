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

test('shows measured and estimated records for a synthetic bench session', async ({ page }, testInfo) => {
  // Each project and retry uses its own equipment, so its comparison group starts empty even though
  // all projects share one test database.
  const equipmentName = `Synthetic records barbell (${testInfo.project.name} ${testInfo.retry + 1})`
  const request = page.request
  const [bench] = (await (await request.get(`${API}/exercises`, { params: { q: benchName } })).json() as
    { id: string; canonical_name: string }[]).filter((item) => item.canonical_name === benchName)
  const equipment = await created<{ id: string }>(await request.post(`${API}/equipment`, {
    data: { name: equipmentName, equipment_type: 'barbell', loading_convention: 'total', execution: 'bilateral' },
  }))
  const set = (weight: number, reps: number, changes: object = {}) => ({
    set_type: 'working', status: 'completed', weight_kg: weight, repetitions: reps, rir: 0, ...changes,
  })
  await created(await request.post(`${API}/workouts`, {
    data: {
      title: `Synthetic records session (${equipmentName})`,
      performed_on: '2026-01-15',
      status: 'completed',
      exercises: [{
        exercise_id: bench.id,
        equipment_id: equipment.id,
        loading_convention: 'total',
        execution: 'bilateral',
        sets: [
          set(60, 5, { set_type: 'warm_up', rir: null }),
          set(80, 9),
          set(95, 8),
          set(100, 1),
          set(105, 0, { set_type: 'failed_attempt', status: 'failed', muscular_failure: true }),
        ],
      }],
    },
  }))

  await page.goto('/')
  await page.getByRole('link', { name: 'Exercise library', exact: true }).click()
  await page.getByLabel('Search exercises', { exact: true }).fill('barbell bench')
  await page.getByRole('link', { name: `Records for ${benchName}`, exact: true }).click()
  const heading = page.getByRole('heading', { name: `Records · ${benchName}`, level: 1 })
  await expect(heading).toBeVisible()
  await expect(page.getByText(/strength model ast-strength-v1/)).toBeVisible()

  const group = page.getByRole('region', { name: `${equipmentName} · Total load · Bilateral`, exact: true })
  const row = (name: string) => group.getByRole('row').filter({
    has: page.getByRole('rowheader', { name, exact: true }),
  })
  await expect(row('Heaviest load')).toContainText('100 kg')
  await expect(row('Heaviest load')).toContainText('Measured')
  await expect(row('Heaviest single')).toContainText('100 kg')
  await expect(row('Heaviest load for 9 repetitions')).toContainText('80 kg')
  const estimated = row('Estimated 1RM')
  await expect(estimated).toContainText('119.13 kg')
  await expect(estimated).toContainText('from 95 kg × 8 effective reps')
  await expect(estimated).toContainText('Estimated')
  await expect(estimated).not.toContainText('Measured')
  await expect(row('Set volume')).toContainText('760 kg')
  await expect(row('Most repetitions at 80 kg')).toContainText('9 reps')
  await expect(group.getByText('Warm-up sets, excluded: 1 set', { exact: true })).toBeVisible()
  await expect(group.getByText('Failed attempts, excluded: 1 set', { exact: true })).toBeVisible()
  await expectNoHorizontalOverflow(page)

  await group.getByText('Estimates per set', { exact: true }).click()
  await expect(group.getByText('Epley 120.33 · Brzycki 117.93 · model divergence 2.4').first()).toBeVisible()
  await expectNoHorizontalOverflow(page)

  // Records are computed for a reference date: before the session there is nothing to compare.
  // The heading names the exercise only once the response for the current query has loaded.
  const referenceDate = page.getByLabel('Reference date', { exact: true })
  const period = page.getByRole('combobox', { name: 'Period', exact: true })
  await referenceDate.fill('2026-01-14')
  await expect(heading).toBeVisible()
  await expect(group).toHaveCount(0)
  // A 30-day window ending 2026-02-20 starts on 2026-01-22, after the session; 90 days include it.
  await referenceDate.fill('2026-02-20')
  await period.selectOption('30')
  await expect(heading).toBeVisible()
  await expect(group).toHaveCount(0)
  await period.selectOption('90')
  await expect(row('Heaviest load')).toContainText('100 kg')
})

test('marks a weighted record that improved only through body mass', async ({ page }, testInfo) => {
  // Body measurements are shared by all projects, so each project and retry uses its own months.
  const year = 2025 - testInfo.retry
  const month = testInfo.project.name === 'mobile' ? '07' : '04'
  const day = (value: number) => `${year}-${month}-${String(value).padStart(2, '0')}`
  const equipmentName = `Synthetic dip belt (${testInfo.project.name} ${testInfo.retry + 1})`
  const exerciseName = 'Weighted Pull-Up'
  const request = page.request
  const [exercise] = (await (await request.get(`${API}/exercises`, { params: { q: exerciseName } })).json() as
    { id: string; canonical_name: string }[]).filter((item) => item.canonical_name === exerciseName)
  const equipment = await created<{ id: string }>(await request.post(`${API}/equipment`, {
    data: { name: equipmentName, equipment_type: 'other', loading_convention: 'added', execution: 'bilateral' },
  }))
  for (const [date, mass] of [[day(1), 80], [day(15), 83]] as const) {
    await created(await request.post(`${API}/body-measurements`, { data: { measured_on: date, body_mass_kg: mass } }))
  }
  const set = (reps: number, rir: number | null) => ({
    set_type: 'working', status: 'completed', weight_kg: 20, repetitions: reps, rir,
  })
  for (const [date, sets] of [[day(2), [set(5, 1)]], [day(16), [set(5, 1), set(3, null)]]] as const) {
    await created(await request.post(`${API}/workouts`, {
      data: {
        title: `Synthetic weighted session (${equipmentName})`,
        performed_on: date,
        status: 'completed',
        exercises: [{
          exercise_id: exercise.id, equipment_id: equipment.id, loading_convention: 'added', execution: 'bilateral', sets,
        }],
      },
    }))
  }

  await page.goto(`/#/exercises/${exercise.id}/records`)
  await page.getByLabel('Reference date', { exact: true }).fill(day(20))
  const group = page.getByRole('region', { name: `${equipmentName} · Added load · Bilateral`, exact: true })
  const row = (name: string) => group.getByRole('row').filter({
    has: page.getByRole('rowheader', { name, exact: true }),
  })
  await expect(row('Heaviest load')).toContainText('103 kg')
  await expect(row('Heaviest load')).toContainText('+3 kg')
  await expect(row('Heaviest load')).toContainText('Body mass only: 80 kg → 83 kg')
  await expect(row('Most repetitions with 20 kg added')).toContainText('5 reps')
  await expect(row('Most repetitions with 20 kg added')).not.toContainText('Body mass only')

  await group.getByText('Estimates per set', { exact: true }).click()
  await expect(group.getByText('RIR not recorded', { exact: true })).toBeVisible()
  await expectNoHorizontalOverflow(page)
})
