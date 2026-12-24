import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page, TestInfo } from '@playwright/test'
import { runLabel, runSlot } from './isolation'

const API = '/api/v1'

/**
 * Next-session targets cover every recent group of the shared test database. Each execution trains in
 * its own year from 2600, far from every other test, on its own bar and under its own workout titles,
 * so its groups and sections are its own. Test 1 uses January, test 2 June.
 */
function dates(testInfo: TestInfo, month: number) {
  const year = 2600 + runSlot(testInfo)
  const day = (date: number) => `${year}-${String(month).padStart(2, '0')}-${String(date).padStart(2, '0')}`
  return { first: day(5), second: day(12), reference: day(15), next: day(16) }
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

const working = (weight: number, repetitions: number) => (
  { set_type: 'working', status: 'completed', weight_kg: weight, repetitions, rir: 2 }
)

async function saveWorkout(
  request: APIRequestContext,
  title: string,
  performedOn: string,
  entries: { exercise: string; bar: string; sets: ReturnType<typeof working>[] }[],
) {
  const response = await request.post(`${API}/workouts`, {
    data: {
      title,
      performed_on: performedOn,
      status: 'completed',
      exercises: entries.map(({ exercise, bar, sets }) => (
        { exercise_id: exercise, equipment_id: bar, loading_convention: 'total', execution: 'bilateral', sets }
      )),
    },
  })
  expect(response.status(), await response.text()).toBe(201)
}

async function openNextSession(page: Page, reference: string) {
  await page.goto('/#/')
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Next workout' }).click()
  await page.getByRole('navigation', { name: 'Next workout views' }).getByRole('link', { name: 'All targets' }).click()
  await expect(page.getByRole('button', { name: 'Save targets' })).toBeVisible()
  await page.getByLabel('Reference date', { exact: true }).fill(reference)
}

async function expectNoHorizontalOverflow(page: Page) {
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(page.viewportSize()!.width)
}

test('next-session targets can be saved and printed', async ({ page }, testInfo) => {
  const label = runLabel(testInfo)
  const day = dates(testInfo, 1)
  const bar = await createBar(page.request, `Synthetic next-session bar (${label})`)
  const bench = await exerciseId(page.request, 'Barbell Bench Press')
  const press = await exerciseId(page.request, 'Barbell Overhead Press')
  const title = `Synthetic upper (${label})`
  await saveWorkout(page.request, title, day.first, [{ exercise: bench, bar, sets: [working(80, 7), working(80, 7), working(80, 7)] }])
  await saveWorkout(page.request, title, day.second, [
    { exercise: bench, bar, sets: [working(80, 8), working(80, 8), working(80, 8)] },
    { exercise: press, bar, sets: [working(40, 8)] },
  ])

  await openNextSession(page, day.reference)
  const section = page.getByRole('region', { name: `Targets from ${title}` })
  await expect(section.getByRole('heading', { level: 2 })).toHaveText(`${title} · last trained ${monthDay(day.second)}`)
  const benchRow = section.getByRole('listitem').filter({ has: page.getByRole('link', { name: 'Barbell Bench Press' }) })
  await expect(benchRow).toContainText('Add load')
  await expect(benchRow).toContainText('40 kg × 5 · 57.5 kg × 3')
  await expect(benchRow).toContainText('3 sets × 5–8 reps · 82.5 kg')
  await expect(benchRow).toContainText('Aim 5 reps per set · RIR 2')
  await expect(benchRow).toContainText('All 3 working sets reached 8 reps, the top of the range.')
  const pressRow = section.getByRole('listitem').filter({ has: page.getByRole('link', { name: 'Barbell Overhead Press' }) })
  await expect(pressRow).toContainText('Not enough history')
  await expect(pressRow).toContainText('No target')
  // Bench press was listed first in its workout, so it comes first in the section.
  await expect(section.getByRole('listitem').first()).toContainText('Barbell Bench Press')

  // The explanation opens from the keyboard.
  const why = benchRow.getByText('Why this target')
  await why.focus()
  await page.keyboard.press('Enter')
  await expect(benchRow.getByText('Next load 82.5 kg, from 80 kg (smallest step 2.5 kg).')).toBeVisible()
  await expect(benchRow).toContainText(`${monthDay(day.second)}: 80 kg × 8, 8, 8`)
  await expectNoHorizontalOverflow(page)

  await page.getByRole('button', { name: 'Save targets' }).click()
  await expect(page.getByRole('status').filter({ hasText: /^Saved \d+ targets?/ })).toBeVisible()
  await expect(benchRow).toContainText(`Saved on ${monthDay(day.reference)}.`)

  await page.emulateMedia({ media: 'print' })
  await expect(page.getByRole('navigation', { name: 'Main navigation' })).toBeHidden()
  await expect(page.getByRole('button', { name: 'Save targets' })).toBeHidden()
  const sheet = page.locator('.print-sheet')
  await expect(sheet.getByRole('heading', { level: 1 })).toHaveText(`Targets of all exercises · ${monthDay(day.reference)}`)
  const table = sheet.getByRole('table').filter({ hasText: title })
  await expect(table.getByRole('columnheader')).toHaveText(['Exercise', 'Warm-up', 'Target', 'Done'])
  const printed = table.getByRole('row').filter({ hasText: 'Barbell Bench Press' })
  await expect(printed).toContainText('3 sets × 5–8 reps · 82.5 kg')
  await expect(printed.getByRole('cell').last()).toHaveText('')
  await page.emulateMedia({ media: 'screen' })
  await expect(sheet).toBeHidden()
})

test('a new range recalibrates and the history takes a manual decision', async ({ page }, testInfo) => {
  const label = runLabel(testInfo)
  const day = dates(testInfo, 6)
  const barName = `Synthetic history bar (${label})`
  const bar = await createBar(page.request, barName)
  const row = await exerciseId(page.request, 'Barbell Bent-Over Row')
  const rangePath = `${API}/progression/rep-ranges/${row}`
  // The range belongs to the exercise, so a repeat starts from the default.
  await page.request.delete(rangePath)
  const title = `Synthetic pull (${label})`
  for (const date of [day.first, day.second]) {
    await saveWorkout(page.request, title, date, [{ exercise: row, bar, sets: [working(60, 10), working(60, 10), working(60, 10)] }])
  }
  try {
    await openNextSession(page, day.reference)
    const target = page.getByRole('region', { name: `Targets from ${title}` }).getByRole('listitem')
      .filter({ has: page.getByRole('link', { name: 'Barbell Bent-Over Row' }) })
    await expect(target).toContainText('3 sets × 8–10 reps · 62.5 kg')
    await page.getByRole('button', { name: 'Save targets' }).click()
    await expect(target).toContainText(`Saved on ${monthDay(day.reference)}.`)

    await target.getByText('Why this target').click()
    const editor = target.getByRole('form', { name: 'Repetition range for Barbell Bent-Over Row' })
    await editor.getByLabel('Lowest').fill('4')
    await editor.getByLabel('Highest').fill('6')
    await editor.getByRole('button', { name: 'Save range' }).click()
    await expect(page.getByRole('status').filter({ hasText: 'Repetition range saved for Barbell Bent-Over Row.' })).toBeVisible()
    await expect(target).toContainText('Recalibrate')
    await expect(target).toContainText('The range changed from 8–10 to 4–6, so the load is recalibrated.')
    await expect(target).toContainText('A target saved on')

    await saveWorkout(page.request, title, day.next, [{ exercise: row, bar, sets: [working(62.5, 8), working(62.5, 8), working(62.5, 8)] }])
    await page.getByRole('link', { name: 'Saved targets' }).click()
    await expect(page.getByRole('heading', { name: 'Saved targets', level: 1 })).toBeVisible()
    const saved = page.getByRole('row').filter({ hasText: barName })
    await expect(saved).toContainText(`Saved for ${monthDay(day.reference)}`)
    await expect(saved).toContainText(`${monthDay(day.next)} · ${title}: 62.5 kg × 8, 8, 8`)
    await expect(saved).toContainText('Computed: Followed')
    await expect(saved).toContainText('Result: Met')
    const decision = saved.getByRole('combobox', { name: `Your decision for Barbell Bent-Over Row, saved for ${monthDay(day.reference)}` })
    await decision.selectOption('modified')
    await expect(decision).toHaveValue('modified')
    await page.reload()
    await expect(page.getByRole('row').filter({ hasText: barName }).getByRole('combobox')).toHaveValue('modified')
    await expectNoHorizontalOverflow(page)
  } finally {
    await page.request.delete(rangePath)
  }
})
