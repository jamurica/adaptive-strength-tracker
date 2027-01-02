import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page } from '@playwright/test'
import { ownExercise, runSlot } from './isolation'

const API = '/api/v1'

async function expectNoHorizontalOverflow(page: Page) {
  const viewport = page.viewportSize()
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(viewport!.width)
}

async function train(request: APIRequestContext, exercise: string, day: string, sets: number) {
  const response = await request.post(`${API}/workouts`, {
    data: {
      title: 'Synthetic year', performed_on: day, status: 'completed',
      exercises: [{
        exercise_id: exercise, loading_convention: 'total', execution: 'bilateral',
        sets: Array.from({ length: sets }, () => ({ set_type: 'working', status: 'completed', weight_kg: 60, repetitions: 8, rir: 2 })),
      }],
    },
  })
  expect(response.status()).toBe(201)
  return `/workouts/${(await response.json() as { id: string }).id}`
}

async function run(request: APIRequestContext, day: string) {
  const response = await request.post(`${API}/cardio`, { data: { kind: 'run', performed_on: day, duration_s: 1800 } })
  expect(response.status()).toBe(201)
  return `/cardio/${(await response.json() as { id: string }).id}`
}

const fact = (page: Page, name: string) => page.locator('.year-facts > div').filter({ has: page.getByText(name, { exact: true }) }).locator('dd')

test('a year has a cell for each day, with its sets and cardio, and leads to the day', async ({ page }, testInfo) => {
  // Two years of its own for each run, far from those of the other tests. 1840 and 1844 are leap years.
  const year = 1840 + 4 * runSlot(testInfo)
  const { id } = await ownExercise(page.request, testInfo, 'year press')
  const made: string[] = []
  const problems: string[] = []
  page.on('pageerror', (error) => problems.push(String(error)))
  page.on('console', (message) => { if (message.type() === 'error') problems.push(message.text()) })
  try {
    for (const [day, sets] of [['02-29', 6], ['05-05', 3], ['05-05', 9], ['12-31', 20]] as const) made.push(await train(page.request, id, `${year}-${day}`, sets))
    for (const day of ['05-05', '05-06']) made.push(await run(page.request, `${year}-${day}`))
    made.push(await train(page.request, id, `${year + 1}-01-01`, 3))

    await page.goto('/#/history')
    await page.getByRole('group', { name: 'History view' }).getByRole('button', { name: 'Year', exact: true }).click()
    await expect(page.locator('.year-panel')).toBeVisible()
    // The year of a month ahead has not begun, so nothing leads to it.
    await page.goto(`/#/history/day/${new Date().getFullYear() + 1}-01-01`)
    await expect(page.getByRole('button', { name: 'Previous month' })).toBeVisible()
    await expect(page.getByRole('link', { name: /^All of / })).toHaveCount(0)
    await page.goto(`/#/history/year/${year}`)
    await expect(page.getByRole('heading', { name: String(year), exact: true })).toBeVisible()
    const grid = page.getByRole('group', { name: `${year}, day by day` })
    await expect(grid.getByRole('link')).toHaveCount(366)
    await expect(fact(page, 'Workouts')).toHaveText('4')
    await expect(fact(page, 'Weeks with a workout')).toHaveText('3')
    await expect(fact(page, 'Counted sets')).toHaveText('38')
    await expect(fact(page, 'Cardio entries')).toHaveText('2')
    await expectNoHorizontalOverflow(page)

    const mark = (day: string) => grid.locator(`[data-day="${year}-${day}"] .year-mark`)
    await expect(mark('05-05')).toHaveAttribute('data-level', '2')
    await expect(mark('05-05')).toHaveAttribute('data-cardio', 'true')
    await expect(mark('05-06')).not.toHaveAttribute('data-level')
    await expect(mark('05-06')).toHaveAttribute('data-cardio', 'true')
    await expect(mark('12-31')).toHaveAttribute('data-level', '4')
    await expect(mark('05-07')).not.toHaveAttribute('data-cardio')

    const line = page.locator('.year-day')
    const both = grid.locator(`[data-day="${year}-05-05"]`)
    if (testInfo.project.name === 'desktop') {
      await both.hover()
      await expect(line).toContainText('2 workouts with 12 counted sets · 1 cardio entry')
      await both.click()
    } else {
      await both.tap()
      await expect(line).toContainText('2 workouts with 12 counted sets · 1 cardio entry')
      // Also for a day far below the top of the year.
      await expect(line).toBeInViewport({ ratio: 1 })
      await grid.locator(`[data-day="${year}-12-31"]`).tap()
      await expect(line).toContainText('1 workout with 20 counted sets')
      await expect(line).toBeInViewport({ ratio: 1 })
      await both.tap()
      await expect(page).toHaveURL(new RegExp(`#/history/year/${year}$`))
      await both.tap()
    }
    await expect(page).toHaveURL(new RegExp(`#/history/day/${year}-05-05$`))
    await expect(page.locator('.history-row')).toHaveCount(2)
    await expect(page.getByRole('region', { name: 'Cardio' })).toContainText('Run')
    await page.getByRole('link', { name: `All of ${year}` }).click()

    // The next year with something is the one after, and it has one week of its own.
    await page.getByRole('link', { name: String(year + 1), exact: true }).click()
    await expect(page.getByRole('heading', { name: String(year + 1), exact: true })).toBeVisible()
    await expect(fact(page, 'Workouts')).toHaveText('1')
    await expect(fact(page, 'Weeks with a workout')).toHaveText('1')
    expect(problems).toEqual([])
  } finally {
    for (const path of made) await page.request.delete(`${API}${path}`)
  }
})

test('the keyboard goes through a year, which is one stop of the Tab key', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop', 'A keyboard at a wide screen')
  const year = 1940 + runSlot(testInfo)
  const { id } = await ownExercise(page.request, testInfo, 'year key press')
  const made = [await train(page.request, id, `${year}-06-12`, 3)]
  try {
    await page.goto(`/#/history/year/${year}`)
    const grid = page.getByRole('group', { name: `${year}, day by day` })
    await expect(grid.locator('a[tabindex="0"]')).toHaveCount(1)
    await grid.locator('a[tabindex="0"]').focus()
    await expect(page.locator('.year-day')).toContainText('1 workout with 3 counted sets')
    for (const [key, day] of [['ArrowDown', '06-13'], ['ArrowRight', '06-20'], ['ArrowUp', '06-19'], ['ArrowLeft', '06-12'], ['End', '12-31'], ['Home', '01-01']]) {
      await page.keyboard.press(key)
      await expect(grid.locator(`[data-day="${year}-${day}"]`)).toBeFocused()
    }
    await expect(page.locator('.year-day')).toContainText('nothing logged')
    await expect(grid.locator('a[tabindex="0"]')).toHaveCount(1)
    await page.keyboard.press('Enter')
    await expect(page).toHaveURL(new RegExp(`#/history/day/${year}-01-01$`))
    await expect(page.getByText('No workouts match these dates and filters.')).toBeVisible()
  } finally {
    for (const path of made) await page.request.delete(`${API}${path}`)
  }
})

test('the year fits every phone, with cells for a finger', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === 'desktop', 'Narrow screens')
  await page.goto('/#/history/year')
  for (const width of [320, 360, 393, 412]) {
    await page.setViewportSize({ width, height: 740 })
    await expect(page.locator('.year-grid')).toBeVisible()
    await expectNoHorizontalOverflow(page)
    const cell = await page.locator('.year-cell').nth(40).boundingBox()
    expect(Math.min(cell!.width, cell!.height)).toBeGreaterThanOrEqual(24)
  }
})
