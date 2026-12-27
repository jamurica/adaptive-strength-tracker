import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page, TestInfo } from '@playwright/test'
import { runLabel, runSlot } from './isolation'

const API = '/api/v1'

interface CatalogEntry { id: string; canonical_name: string; loading_convention: string; execution: string }
type Entries = Record<string, [number, number]>

const dayA: Entries = {
  'Leg Press': [100, 10], 'Barbell Bench Press': [80, 6], 'Seated Cable Row': [50, 10], 'Dumbbell Biceps Curl': [12, 10],
}
const dayB: Entries = {
  'Barbell Romanian Deadlift': [80, 10], 'Incline Dumbbell Press': [26, 10], 'Lat Pulldown': [60, 10],
  'Cable Triceps Pushdown': [25, 10],
}

/**
 * A proposal reads the owner's whole log, and saving one needs a date after every logged workout. So
 * each execution trains in its own year from 2800, later than every other test, and deletes its
 * workouts at the end. Saved proposals stay: another execution can find one and replaces it.
 */
function dates(testInfo: TestInfo, month: number) {
  const year = 2800 + runSlot(testInfo)
  return (day: number) => `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
}

const shownDate = (key: string) => {
  const [year, month, day] = key.split('-').map(Number)
  const date = new Date(2000, month - 1, day)
  date.setFullYear(year)
  return new Intl.DateTimeFormat('en', { dateStyle: 'medium' }).format(date)
}

class Log {
  private readonly created: string[] = []
  private readonly request: APIRequestContext
  private readonly catalog: Map<string, CatalogEntry>

  private constructor(request: APIRequestContext, catalog: Map<string, CatalogEntry>) {
    this.request = request
    this.catalog = catalog
  }

  static async open(request: APIRequestContext) {
    const items = await (await request.get(`${API}/exercises`, { params: { limit: 200 } })).json() as CatalogEntry[]
    return new Log(request, new Map(items.map((item) => [item.canonical_name, item])))
  }

  async add(title: string, day: string, entries: Entries, equipment: Record<string, string> = {}) {
    const response = await this.request.post(`${API}/workouts`, {
      data: {
        title,
        performed_on: day,
        status: 'completed',
        exercises: Object.entries(entries).map(([name, [weight, repetitions]]) => {
          const exercise = this.catalog.get(name)!
          const bodyweight = exercise.loading_convention === 'bodyweight'
          return {
            exercise_id: exercise.id,
            equipment_id: equipment[name] ?? null,
            loading_convention: exercise.loading_convention,
            execution: exercise.execution,
            sets: Array.from({ length: 3 }, () => (
              { set_type: 'working', status: 'completed', weight_kg: bodyweight ? null : weight, repetitions }
            )),
          }
        }),
      },
    })
    expect(response.status(), await response.text()).toBe(201)
    this.created.push((await response.json() as { id: string }).id)
  }

  last() {
    return this.created[this.created.length - 1]
  }

  async clean() {
    for (const id of this.created) await this.request.delete(`${API}/workouts/${id}`)
  }
}

async function openPage(page: Page, day: string, exercises: string) {
  await page.goto('/#/')
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Next workout' }).click()
  await expect(page.getByRole('heading', { name: 'Next workout', level: 1 })).toBeVisible()
  await page.getByLabel('Workout date').fill(day)
  await expect(page.getByRole('heading', { name: `Workout for ${shownDate(day)}`, level: 2 })).toBeVisible()
  await page.getByRole('combobox', { name: 'Exercises', exact: true }).selectOption(exercises)
  await expect(page.getByRole('region', { name: 'Proposed exercises' })).toHaveAttribute('aria-busy', 'false')
}

async function expectNoHorizontalOverflow(page: Page) {
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(page.viewportSize()!.width)
}

test('a proposal is changed, accepted, printed and compared with the workout', async ({ page }, testInfo) => {
  const day = dates(testInfo, 3)
  const label = runLabel(testInfo)
  const log = await Log.open(page.request)
  try {
    for (const [date, entries] of [[2, dayA], [5, dayB], [8, dayA], [11, dayB]] as const) {
      await log.add(`Synthetic plan day ${date} (${label})`, day(date), entries)
    }
    await openPage(page, day(14), '5')

    // One entry in the navigation with two tabs that explain each other.
    const main = page.getByRole('navigation', { name: 'Main navigation' })
    const tabs = page.getByRole('navigation', { name: 'Next workout views' })
    await expect(main.getByRole('link', { name: 'Next session' })).toHaveCount(0)
    await expect(tabs.getByRole('link', { name: 'Proposed workout' })).toHaveAttribute('aria-current', 'page')
    await expect(page.getByText('What to train next, from what you trained recently')).toContainText('without choosing among them')
    await tabs.getByRole('link', { name: 'All targets' }).click()
    await expect(page).toHaveURL(/#\/progression$/)
    await expect(tabs.getByRole('link', { name: 'All targets' })).toHaveAttribute('aria-current', 'page')
    await expect(main.getByRole('link', { name: 'Next workout' })).toHaveAttribute('aria-current', 'page')
    await expect(page.getByText('Proposed workout chooses what to train')).toBeVisible()
    await tabs.getByRole('link', { name: 'Proposed workout' }).click()
    await page.getByLabel('Workout date').fill(day(14))
    await page.getByRole('combobox', { name: 'Exercises', exact: true }).selectOption('5')

    const list = page.getByRole('region', { name: 'Proposed exercises' })
    const items = list.locator('.plan-item')
    await expect(items).toHaveCount(5)
    await expect(list.locator('.plan-place')).toHaveCount(5)
    for (const place of ['Legs or glutes', 'Chest', 'Back', 'Arms or shoulders', 'Largest need']) {
      await expect(list.getByText(place, { exact: true })).toHaveCount(1)
    }
    await expect(list).toContainText('Not saved')
    const chest = items.filter({ has: page.getByText('Chest', { exact: true }) })
    const proposed = (await chest.getByRole('heading', { level: 3 }).getByRole('link').textContent())!
    await expect(chest).toContainText(/sets × \d+–\d+ reps/)
    await expect(chest).toContainText(/Chest: [\d.]+ sets a week/)
    await expectNoHorizontalOverflow(page)

    // The turn makes no claim about the other regions.
    // Its text depends on the direct work that other tests of this run left in the history.
    await expect(list).toContainText(/Turn of the (biceps|triceps|shoulders): (no direct work logged yet|.+ Arms and shoulders take turns)\./)
    await expect(list).not.toContainText('longest')

    // Opening the page stored nothing; a swap stores and accepts the workout with that change.
    const use = chest.getByRole('button', { name: /^Use .+ instead of / }).first()
    const substitute = (await use.getAttribute('aria-label'))!.replace(/^Use (.+) instead of .+$/, '$1')
    await use.click()
    await expect(chest.getByRole('link', { name: substitute })).toBeVisible()
    await expect(chest).toContainText(`Swapped in for ${proposed}.`)
    await expect(list).toContainText('Accepted with changes')
    await expect(items).toHaveCount(5)

    await page.reload()
    await expect(page.getByRole('heading', { name: `Workout for ${shownDate(day(14))}`, level: 2 })).toBeVisible()
    await expect(chest.getByRole('link', { name: substitute })).toBeVisible()
    await expect(page.getByRole('combobox', { name: 'Exercises', exact: true })).toHaveValue('5')

    // The same workout on one page, to photograph it: no column to write in.
    await page.getByRole('button', { name: 'Show on one page' }).click()
    const onePage = page.getByRole('dialog', { name: 'Workout on one page' })
    await expect(onePage.getByRole('columnheader')).toHaveText(['Exercise', 'Warm-up', 'Target', 'Substitutes'])
    await expect(onePage.getByRole('row')).toHaveCount(6)
    await page.keyboard.press('Escape')
    await expect(onePage).toBeHidden()

    await page.emulateMedia({ media: 'print' })
    const sheet = page.locator('.print-sheet')
    await expect(sheet.getByRole('heading', { level: 1 })).toHaveText(`Next workout · ${shownDate(day(14))}`)
    await expect(sheet.getByRole('columnheader')).toHaveText(['Exercise', 'Warm-up', 'Target', 'Substitutes', 'Done'])
    await expect(sheet.getByRole('row')).toHaveCount(6)
    await expect(sheet.getByRole('row').filter({ hasText: `. ${substitute}` })).toContainText(/reps/)
    await expect(page.getByRole('button', { name: 'Print' })).toBeHidden()
    await page.emulateMedia({ media: 'screen' })

    // A forgotten workout from before the day of saving only changes the history.
    const history = page.getByRole('region', { name: 'Saved proposals' })
    const done = history.getByRole('listitem', { name: `Proposal for ${shownDate(day(14))}` })
    await log.add(`Synthetic late entry (${label})`, `${1900 + runSlot(testInfo)}-03-10`, { 'Dumbbell Shrug': [20, 10] })
    await page.reload()
    await expect(page.getByRole('region', { name: 'Why this is a new proposal' })).toContainText('Your logged workouts changed.')
    await expect(done).toContainText('No workout dated on or after the day it was saved yet.')
    await expect(done).not.toContainText('Also trained')

    // The next logged workout is the outcome: the chest exercise as accepted, plus one of its own.
    const title = `Synthetic plan outcome (${label})`
    await log.add(title, day(14), { [substitute]: [30, 8], 'Dumbbell Shrug': [20, 10] })
    await page.reload()
    await expect(done).toContainText(`${shownDate(day(14))} · ${title}: 1 trained`)
    await expect(done).toContainText('Also trained: Dumbbell Shrug.')
    await expect(done).toContainText(`${substitute} – Trained`)
    await expect(page.getByRole('region', { name: 'Why this is a new proposal' })).toContainText('Your logged workouts changed.')
    await expectNoHorizontalOverflow(page)
    await done.getByRole('link', { name: 'Open the workout' }).click()
    await expect(page.getByLabel('Workout name', { exact: true })).toHaveValue(title)
  } finally {
    await log.clean()
  }
})

test('the addresses of the former Next session page still work', async ({ page }) => {
  const main = page.getByRole('navigation', { name: 'Main navigation' })
  await page.goto('/#/progression')
  await expect(page.getByRole('heading', { name: 'Next workout', level: 1 })).toBeVisible()
  await expect(page.getByLabel('Reference date', { exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Saved targets' }).click()
  await expect(page).toHaveURL(/#\/progression\/history$/)
  await expect(page.getByRole('heading', { name: 'Saved targets', level: 1 })).toBeVisible()
  await expect(main.getByRole('link', { name: 'Next workout' })).toHaveAttribute('aria-current', 'page')
  await page.getByRole('link', { name: 'Back to all targets' }).click()
  await expect(page.getByLabel('Reference date', { exact: true })).toBeVisible()
})

test('a refused save shows the current proposal', async ({ page }, testInfo) => {
  const day = dates(testInfo, 5)
  const label = runLabel(testInfo)
  const log = await Log.open(page.request)
  try {
    for (const [date, entries] of [[2, dayA], [5, dayB], [8, dayA]] as const) {
      await log.add(`Synthetic outdated day ${date} (${label})`, day(date), entries)
    }
    await openPage(page, day(14), '5')
    const list = page.getByRole('region', { name: 'Proposed exercises' })
    const shown = await list.getByRole('heading', { level: 3 }).allTextContents()
    // Another tab logs a workout, so the page is outdated.
    await log.add(`Synthetic outdated day 11 (${label})`, day(11), dayB)
    await page.getByRole('button', { name: 'Accept', exact: true }).click()
    await expect(page.getByRole('alert')).toContainText('The proposal changed meanwhile.')
    await expect(list).toHaveAttribute('aria-busy', 'false')
    await expect.poll(() => list.getByRole('heading', { level: 3 }).allTextContents()).not.toEqual(shown)
    await expect(list).toContainText('Not saved')
  } finally {
    await log.clean()
  }
})

test('one click accepts and prints, and the actions stay in sight', async ({ page }, testInfo) => {
  const day = dates(testInfo, 7)
  const label = runLabel(testInfo)
  await page.addInitScript(() => {
    window.print = () => {
      const shown = (selector: string) => document.querySelector(selector)!.textContent!
      document.documentElement.dataset.printed = `${shown('.print-sheet h1')} · ${shown('.plan-actions .action-badge')}`
    }
  })
  const log = await Log.open(page.request)
  try {
    for (const [date, entries] of [[2, dayA], [5, dayB], [8, dayA]] as const) {
      await log.add(`Synthetic print day ${date} (${label})`, day(date), entries)
    }
    await openPage(page, day(14), '5')
    const list = page.getByRole('region', { name: 'Proposed exercises' })
    await page.getByRole('button', { name: 'Accept and print' }).click()
    await expect(page.locator('html')).toHaveAttribute('data-printed', `Next workout · ${shownDate(day(14))} · Accepted`)
    await expect(list.locator('.action-badge')).toHaveText('Accepted')
    const print = page.getByRole('button', { name: 'Print', exact: true })
    if (testInfo.project.name !== 'desktop') return
    // The button that was pressed is gone; the focus is on what took its place.
    await expect(print).toBeFocused()

    // A swap far below: the new name takes the focus, and Print is still in sight.
    const item = list.locator('.plan-item').nth(3)
    await item.getByRole('button', { name: /^Use .+ instead of / }).first().click()
    await expect(list.locator('.action-badge')).toHaveText('Accepted with changes')
    await expect(item.getByRole('heading', { level: 3 }).getByRole('link')).toBeFocused()
    await expect(print).toBeInViewport()
    await expect(page.locator('.notification')).toBeInViewport()

    // A forgotten workout of an earlier day gives a new proposal, and the result says so.
    await log.add(`Synthetic forgotten day (${label})`, day(1), dayB)
    await page.goto(`/#/history/saved/${log.last()}`)
    const result = page.getByRole('region', { name: 'After this workout', exact: true })
    // Whether it answers a proposal depends on the tests before this one, which leave theirs behind.
    await expect(result).toContainText('You accepted another proposal before this workout was entered.')
    await expect(result).toContainText('nothing earlier to compare with: Barbell Romanian Deadlift (no equipment recorded)')
  } finally {
    await log.clean()
  }
})

test('a gym limits the exercises and a rejection is kept with its reason', async ({ page }, testInfo) => {
  const day = dates(testInfo, 9)
  const label = runLabel(testInfo)
  const gymName = `Synthetic plan gym (${label})`
  const log = await Log.open(page.request)
  const created = await page.request.post(`${API}/equipment`, {
    data: {
      name: `Synthetic plan bar (${label})`, gym_name: gymName, equipment_type: 'barbell', loading_convention: 'total',
      execution: 'bilateral',
    },
  })
  expect(created.status(), await created.text()).toBe(201)
  try {
    for (const [date, entries] of [[2, dayA], [5, dayB], [8, dayA], [11, dayB]] as const) {
      await log.add(`Synthetic gym day ${date} (${label})`, day(date), entries)
    }
    await openPage(page, day(14), '5')
    const list = page.getByRole('region', { name: 'Proposed exercises' })
    await page.getByRole('combobox', { name: 'Gym', exact: true }).selectOption({ label: gymName })
    await expect(list.getByRole('heading', { level: 2 })).toHaveText(`Workout for ${shownDate(day(14))} · ${gymName}`)
    // Everything above the proposal is short, also at a gym without a saved list of equipment.
    if (testInfo.project.name === 'desktop') {
      await page.setViewportSize({ width: 1366, height: 768 })
      await page.evaluate(() => window.scrollTo(0, 0))
      await expect(list.locator('.plan-item').first()).toBeInViewport({ ratio: 1 })
      await expect(list.locator('.plan-item').nth(1).getByRole('heading', { level: 3 })).toBeInViewport({ ratio: 1 })
    }
    await page.getByText(`Equipment at ${gymName} (no list saved yet)`, { exact: true }).click()
    const equipment = page.getByRole('form', { name: `Equipment at ${gymName}` })
    await expect(equipment).toContainText('No list saved yet')
    await expect(equipment).toContainText('Exercises you logged on the 1 registered device of this gym are always included.')
    await expect(equipment.getByRole('checkbox', { name: 'Barbell' })).toBeChecked()
    await equipment.getByRole('checkbox', { name: 'Barbell' }).uncheck()
    await equipment.getByRole('checkbox', { name: 'Cable' }).check()
    await equipment.getByRole('button', { name: 'Save equipment' }).click()
    await expect(page.getByRole('status').filter({ hasText: `Equipment saved for ${gymName}.` })).toBeVisible()
    await expect(list).toHaveAttribute('aria-busy', 'false')
    // The size chosen before the gym stays.
    await expect(page.getByRole('combobox', { name: 'Exercises', exact: true })).toHaveValue('5')
    await expect(list.getByRole('link', { name: 'Leg Press', exact: true })).toHaveCount(0)

    await page.getByRole('button', { name: 'Save for later' }).click()
    await expect(list).toContainText('Saved, not decided')
    await page.getByRole('button', { name: 'Accept', exact: true }).click()
    await expect(list.locator('.action-badge')).toHaveText('Accepted')

    const back = list.locator('.plan-item').filter({ has: page.getByText('Back', { exact: true }) })
    const refused = (await back.getByRole('heading', { level: 3 }).getByRole('link').textContent())!
    await page.getByRole('button', { name: 'Reject…' }).click()
    const dialog = page.getByRole('dialog', { name: 'Reject this workout' })
    await expect(dialog.getByRole('checkbox').first()).toBeFocused()
    await expect(dialog).toContainText('basic exercises join the choice, then the rest of the library')
    await expect(dialog).toContainText('Without a tick, the next proposal can be the same.')
    await dialog.getByRole('checkbox', { name: refused, exact: true }).check()
    await dialog.getByLabel('Reason (optional)').fill(`Synthetic reason (${label})`)
    await dialog.getByRole('button', { name: 'Reject workout' }).click()
    await expect(dialog).toBeHidden()
    await expect(list).toContainText('Not saved')
    // Whether the next one leaves the exercise out depends on the rest of the history (tests/test_planning_api.py).
    await expect(list.locator('.plan-item')).toHaveCount(5)
    const rejected = page.getByRole('region', { name: 'Saved proposals' }).getByRole('listitem')
      .filter({ hasText: `Synthetic reason (${label})` }).first()
    await expect(rejected).toContainText('Rejected')
    await expect(rejected).toContainText(`${refused} – proposed less often`)
    await expectNoHorizontalOverflow(page)
  } finally {
    await log.clean()
  }
})

test('a saved proposal stays after a change of the training profile, and a new one is made on request', async ({ page }, testInfo) => {
  const day = dates(testInfo, 9)
  const label = runLabel(testInfo)
  const log = await Log.open(page.request)
  const profile = async (name: string | null) => {
    expect((await page.request.put(`${API}/settings/profile`, { data: { profile: name } })).status()).toBe(200)
  }
  try {
    for (const [date, entries] of [[2, dayA], [5, dayB], [8, dayA], [11, dayB]] as const) {
      await log.add(`Synthetic profile day ${date} (${label})`, day(date), entries)
    }
    await openPage(page, day(14), '5')
    const list = page.getByRole('region', { name: 'Proposed exercises' })
    await list.getByRole('button', { name: 'Accept', exact: true }).click()
    await expect(list).toContainText('Accepted')
    const saved = await list.locator('.plan-item h3').allTextContents()
    const chest = list.locator('.plan-item').filter({ has: page.getByText('Chest', { exact: true }) })

    await profile('strength')
    await page.reload()
    await expect(list).toContainText('was made with the profile Hybrid and stays as it is. Your profile is Strength now.')
    await expect(list.locator('.plan-item h3')).toHaveText(saved)
    await expect(chest).toContainText('3 sets')
    await expect(page.getByText('Profile Hybrid, rules ast-plan-v4.')).toBeVisible()

    // The new one is for the same day and is not saved before it is accepted.
    await list.getByRole('button', { name: 'Propose with Strength' }).click()
    await expect(page.getByRole('heading', { name: `Workout for ${shownDate(day(14))}`, level: 2 })).toBeVisible()
    await expect(page.getByText('You use another training profile.')).toBeVisible()
    await expect(list).toContainText('Not saved')
    await expect(chest).toContainText('4 sets')
    await expect(page.getByRole('combobox', { name: 'Sets per exercise' }).locator('option').first()).toHaveText('Strength (4)')
    await expect(page.getByText('Profile Strength, rules ast-plan-v4-strength-v2.')).toBeVisible()
    await expectNoHorizontalOverflow(page)
    await list.getByRole('button', { name: 'Back to the saved proposal' }).click()
    await expect(list).toContainText('was made with the profile Hybrid')
    await expect(list.locator('.plan-item h3')).toHaveText(saved)

    await list.getByRole('button', { name: 'Propose with Strength' }).click()
    await list.getByRole('button', { name: 'Accept', exact: true }).click()
    await expect(list).toContainText('Accepted')
    await expect(list.getByRole('button', { name: 'Propose with Strength' })).toHaveCount(0)
    await expect(page.getByText('Profile Strength, rules ast-plan-v4-strength-v2.')).toBeVisible()

    await page.getByRole('navigation', { name: 'Next workout views' }).getByRole('link', { name: 'All targets' }).click()
    await page.getByLabel('Reference date').fill(day(14))
    await expect(page.getByText('Profile Strength, rules ast-progression-v3-strength-v2;')).toBeVisible()
    const bench = page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: 'Barbell Bench Press' }) })
    await bench.locator('summary').click()
    await expect(bench).toContainText('3–6 reps (Profile Strength)')
  } finally {
    await profile(null)
    await log.clean()
  }
})

/** Only the weeks of this test: they change the proposals of every later test on the same days. */
async function removeWeeks(request: APIRequestContext, mine: (firstDay: string) => boolean) {
  const { weeks } = await (await request.get(`${API}/lighter-weeks`)).json() as { weeks: { id: string; starts_on: string }[] }
  for (const week of weeks.filter((item) => mine(item.starts_on))) await request.delete(`${API}/lighter-weeks/${week.id}`)
}

test('a lighter week lowers the same exercises, and its workouts leave the targets alone', async ({ page }, testInfo) => {
  const day = dates(testInfo, 11)
  const label = runLabel(testInfo)
  const log = await Log.open(page.request)
  const target = async (date: string) => {
    const { groups } = await (await page.request.get(`${API}/progression/next-session`, { params: { as_of: date } })).json() as {
      groups: { group: { exercise_name: string }; action: string; target: unknown }[]
    }
    const found = groups.find((item) => item.group.exercise_name === 'Barbell Bench Press')!
    return { action: found.action, target: found.target }
  }
  try {
    for (const [date, entries] of [[2, dayA], [5, dayB], [8, dayA], [11, dayB]] as const) {
      await log.add(`Synthetic plan day ${date} (${label})`, day(date), entries)
    }
    await openPage(page, day(14), '4')
    const list = page.getByRole('region', { name: 'Proposed exercises' })
    const names = () => list.locator('.plan-item h3 a').allTextContents()
    const ordinary = await names()
    await expect(list.getByText('On an ordinary day')).toHaveCount(0)
    await list.getByRole('button', { name: 'Accept', exact: true }).click()
    await expect(list.locator('.action-badge')).toHaveText('Accepted')

    const control = page.locator('.lighter-week')
    const summary = control.locator('summary')
    await expect(summary).toContainText('Lighter week')
    await summary.click()
    await expect(control.getByText('AST does not suggest it and does not judge how tired you are.')).toBeVisible()
    await control.getByLabel('First lighter day').fill(day(13))
    await expect(control.getByText(`7 days, until ${shownDate(day(19))}.`)).toBeVisible()
    await expectNoHorizontalOverflow(page)
    await control.getByRole('button', { name: 'Switch on' }).click()

    // The accepted workout is made again: the same exercises, each beside its ordinary target.
    await expect(list.getByText('Lighter week: the same exercises with fewer sets and lighter loads.')).toBeVisible()
    await expect(page.getByRole('region', { name: 'Why this is a new proposal' }))
      .toContainText('A lighter week was switched on, changed or undone.')
    await expect(list.getByText('On an ordinary day:')).toHaveCount(4)
    expect(await names()).toEqual(ordinary)
    await expect(list.locator('.plan-item').first()).toContainText(/2 sets × .+On an ordinary day: 3 sets, /)
    await expectNoHorizontalOverflow(page)
    await page.getByRole('button', { name: 'Show on one page' }).click()
    await expect(page.getByRole('dialog', { name: 'Workout on one page' })).toContainText('Lighter week: the same exercises')
    await page.keyboard.press('Escape')
    await page.emulateMedia({ media: 'print' })
    await expect(page.locator('.print-sheet .sheet-lighter')).toHaveText('Lighter week: the same exercises with fewer sets and lighter loads.')
    await page.emulateMedia({ media: 'screen' })

    // A light workout changes no target. The page All targets says that it shows the ordinary ones.
    const before = await target(day(21))
    await log.add(`Synthetic light day (${label})`, day(14), { 'Barbell Bench Press': [70, 6] })
    expect(await target(day(21))).toEqual(before)
    await page.getByRole('navigation', { name: 'Next workout views' }).getByRole('link', { name: 'All targets' }).click()
    await page.getByLabel('Reference date', { exact: true }).fill(day(19))
    await expect(page.getByText(`This day is in a lighter week, until ${shownDate(day(19))}.`)).toBeVisible()
    await page.getByLabel('Reference date', { exact: true }).fill(day(20))
    await expect(page.locator('.target-row').first()).toBeVisible()
    await expect(page.getByText('This day is in a lighter week')).toHaveCount(0)
    const bench = page.locator('.target-row').filter({ has: page.getByRole('link', { name: 'Barbell Bench Press', exact: true }) })
    await bench.getByText('Why this target').click()
    await expect(bench).toContainText('1 session of a lighter week is left out here')

    // Other days leave the workout out of the week, and then its lighter load counts.
    await page.goto('/#/next-workout')
    await summary.click()
    const row = control.getByRole('listitem').filter({ hasText: shownDate(day(13)) })
    await expect(row).toContainText('1 workout')
    await row.getByRole('button', { name: /^Change the days of / }).click()
    const dialog = page.getByRole('dialog', { name: 'Change the days' })
    await expect(dialog.getByLabel('First lighter day')).toBeFocused()
    await dialog.getByLabel('First lighter day').fill(day(15))
    await expect(dialog.getByLabel('Last lighter day')).toHaveValue(day(21))
    await dialog.getByLabel('Last lighter day').fill(day(16))
    await dialog.getByRole('button', { name: 'Save the days' }).click()
    await expect(dialog).toBeHidden()
    const moved = control.getByRole('listitem').filter({ hasText: `${shownDate(day(15))} – ${shownDate(day(16))}` })
    await expect(moved).toContainText('0 workouts')
    expect(await target(day(21))).not.toEqual(before)

    // Two weeks cannot share a day, and the refusal names the other one.
    await control.getByLabel('First lighter day').fill(day(12))
    await control.getByRole('button', { name: 'Switch on' }).click()
    await expect(page.getByRole('alert')).toContainText(`The lighter week from ${day(15)} to ${day(16)} has some of these days.`)

    await moved.getByRole('button', { name: /^Undo / }).click()
    await expect(moved).toHaveCount(0)
    await expect(summary).toBeFocused()
  } finally {
    await removeWeeks(page.request, (first) => first.startsWith(day(1).slice(0, 5)))
    await log.clean()
  }
})

test('a lighter week from today is named on the dashboard and ends with one click', async ({ page }) => {
  const isToday = async () => {
    const { today, weeks } = await (await page.request.get(`${API}/lighter-weeks`)).json() as {
      today: string; weeks: { starts_on: string }[]
    }
    return { today, on: weeks.some((week) => week.starts_on === today) }
  }
  const { today } = await isToday()
  try {
    await page.goto('/#/next-workout')
    const control = page.locator('.lighter-week')
    const summary = control.locator('summary')
    await summary.focus()
    await page.keyboard.press('Enter')
    await control.getByLabel('First lighter day').fill(today)
    await control.getByRole('button', { name: 'Switch on' }).press('Enter')
    await expect(summary).toContainText('Lighter week until')
    const row = control.getByRole('listitem').filter({ hasText: '· now' })
    await expect(row).toHaveCount(1)

    // Later workouts of other tests can be in the history, so the dashboard is asked for today.
    await page.route('**/planning/next-workout', (route) => route.continue({ url: `${route.request().url()}?as_of=${today}` }))
    await page.goto('/#/')
    await expect(page.locator('.next-summary')).toContainText('Lighter week')

    await page.goto('/#/next-workout')
    await summary.click()
    // Another test of this run can have left a workout of today, and then today stays in the week.
    const logged = await (await page.request.get(`${API}/workouts`)).json() as { performed_on: string }[]
    const trained = logged.some((workout) => workout.performed_on === today)
    await expect(row.getByText('Today stays in it, because you logged a workout today.')).toHaveCount(trained ? 1 : 0)
    await row.getByRole('button', { name: 'End now' }).click()
    await expect(control.getByRole('button', { name: 'End now' })).toHaveCount(0)
    if (trained) await expect(row).toContainText(`${shownDate(today)} – ${shownDate(today)}`)
    else await expect(row).toHaveCount(0)
    expect((await isToday()).on).toBe(trained)
  } finally {
    await removeWeeks(page.request, (first) => first === today)
  }
})
