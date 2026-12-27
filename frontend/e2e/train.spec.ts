import { expect, test } from '@playwright/test'
import type { APIRequestContext, BrowserContext, Page, TestInfo } from '@playwright/test'
import { runLabel, runSlot } from './isolation'

const API = '/api/v1'
const bench = 'Barbell Bench Press'

interface StoredSet { id: string; weight_kg: number | null; repetitions: number; rir: number | null; set_type: string; status: string }
interface StoredExercise { id: string; exercise_id: string; exercise_name: string; notes: string | null; sets: StoredSet[] }
interface StoredWorkout {
  id: string; title: string; status: string; performed_on: string; revision: number; notes: string | null; exercises: StoredExercise[]
}

/**
 * Each execution trains in its own year from 4000 and deletes its workouts, because the last workout
 * and a proposal depend on the whole log. The clock of the browser stands on that day.
 */
function dayOf(testInfo: TestInfo, block: number, day: number) {
  return `${4000 + block * 100 + runSlot(testInfo)}-06-${String(day).padStart(2, '0')}`
}

const line = (page: Page) => page.getByRole('status').filter({ hasText: /^(Saved on|Nothing recorded|Not saved)/ })
// After a second lost answer the next attempt comes 4 seconds later, so the usual 5 seconds are too short.
const onServer = (page: Page) => expect(line(page)).toHaveText(/^Saved on the server, \d\d:\d\d$/, { timeout: 15_000 })
const saveButton = (page: Page, number: number) => page.getByRole('button', { name: `Save set ${number}`, exact: true })
const idOf = (page: Page) => /#\/train\/([0-9a-f-]+)$/.exec(page.url())![1]

async function stored(request: APIRequestContext, id: string): Promise<StoredWorkout> {
  const response = await request.get(`${API}/workouts/${id}`)
  expect(response.status()).toBe(200)
  return await response.json() as StoredWorkout
}
const setsOf = (workout: StoredWorkout, index = 0) => workout.exercises[index].sets.map((set) => [set.weight_kg, set.repetitions, set.rir])

async function enter(page: Page, weight: string, repetitions: string) {
  await page.getByLabel('Load (kg)', { exact: true }).fill(weight)
  await page.getByLabel('Repetitions', { exact: true }).fill(repetitions)
}

/** Starts an empty workout with one exercise and names it, so that failures are easy to find. */
async function startEmpty(page: Page) {
  await page.goto('/#/train')
  await page.getByRole('button', { name: 'Start empty', exact: true }).click()
  await page.getByLabel('Search exercises').fill('barbell bench')
  await page.getByRole('button', { name: bench, exact: true }).click()
  await expect(page.getByRole('heading', { name: bench, level: 2 })).toBeVisible()
  await expect(line(page)).toHaveText('Nothing recorded yet.')
  return idOf(page)
}

async function remove(request: APIRequestContext, ids: string[]) {
  for (const id of ids) await request.delete(`${API}/workouts/${id}`)
}

async function catalogIds(request: APIRequestContext) {
  const items = await (await request.get(`${API}/exercises`, { params: { limit: 200 } })).json() as {
    id: string; canonical_name: string; loading_convention: string; execution: string
  }[]
  return new Map(items.map((item) => [item.canonical_name, item]))
}

async function addWorkout(request: APIRequestContext, title: string, day: string, entries: Record<string, [number, number][]>, status = 'completed') {
  const catalog = await catalogIds(request)
  const response = await request.post(`${API}/workouts`, {
    data: {
      title, performed_on: day, status,
      exercises: Object.entries(entries).map(([name, sets]) => {
        const { id, loading_convention, execution } = catalog.get(name)!
        return {
          exercise_id: id, loading_convention, execution, notes: 'Synthetic note',
          sets: sets.map(([weight_kg, repetitions]) => ({ set_type: 'working', status: 'completed', weight_kg, repetitions, rir: 1 })),
        }
      }),
    },
  })
  expect(response.status(), await response.text()).toBe(201)
  return (await response.json() as { id: string }).id
}

/** Saves the workout as the workout form or another device would. */
async function editOnServer(request: APIRequestContext, id: string, change: (workout: StoredWorkout) => void) {
  const { revision, ...workout } = await stored(request, id)
  change({ ...workout, revision })
  const pick = <T extends object>(value: T, keys: string[]) => Object.fromEntries(keys.map((key) => [key, value[key as keyof T]]))
  const response = await request.put(`${API}/workouts/${id}`, {
    data: {
      ...pick(workout, ['title', 'performed_on', 'status', 'notes', 'readiness']), revision,
      exercises: workout.exercises.map((entry) => ({
        ...pick(entry, ['id', 'exercise_id', 'equipment_id', 'original_name', 'loading_convention', 'execution', 'notes', 'discomfort', 'sets']),
      })),
    },
  })
  expect(response.status(), await response.text()).toBe(200)
}

async function expectPhoneLayout(page: Page) {
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(page.viewportSize()!.width)
  const small = await page.locator('.workout-screen').evaluate((screen) => [...screen.querySelectorAll('button, .button, .icon-button, input, select, summary')]
    .filter((item) => (item as HTMLElement).offsetParent !== null && (item as HTMLInputElement).type !== 'checkbox')
    .filter((item) => {
      const { width, height } = item.getBoundingClientRect()
      return width < 44 || height < 43.99 || (item.matches('input, select, textarea') && parseFloat(getComputedStyle(item).fontSize) < 16)
    }).map((item) => item.outerHTML.slice(0, 120)))
  expect(small).toEqual([])
}

test('an accepted proposal becomes a workout set by set', async ({ page }, testInfo) => {
  const day = (value: number) => dayOf(testInfo, 0, value)
  const label = runLabel(testInfo)
  const created: string[] = []
  const today = day(14)
  // The server keeps its own calendar, so the page asks for the day of the browser. The size is given,
  // because the usual one also depends on the workouts of the other tests.
  await page.clock.setFixedTime(new Date(`${today}T10:00:00`))
  await page.route('**/planning/next-workout', (route) => route.continue({ url: `${route.request().url()}?as_of=${today}&exercises=4` }))
  try {
    const pushDay = { 'Leg Press': [[100, 10], [100, 10]], [bench]: [[80, 6], [80, 6]], 'Seated Cable Row': [[50, 10], [50, 10]] } as Record<string, [number, number][]>
    const pullDay = { 'Barbell Romanian Deadlift': [[80, 10], [80, 10]], 'Lat Pulldown': [[60, 10], [60, 10]], 'Dumbbell Biceps Curl': [[12, 10], [12, 10]] } as Record<string, [number, number][]>
    for (const [value, entries] of [[2, pushDay], [5, pullDay], [8, pushDay], [11, pullDay]] as const) {
      created.push(await addWorkout(page.request, `Synthetic train day ${value} (${label})`, day(value), entries))
    }
    await page.goto('/#/train')
    const card = page.getByRole('region', { name: 'Accepted proposal' })
    await expect(card.getByText('No accepted proposal is waiting.')).toBeVisible()
    await card.getByRole('link', { name: 'Open Next workout' }).click()
    await expect(page.getByRole('region', { name: 'Proposed exercises' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Log set by set' })).toHaveCount(0)
    await page.getByRole('button', { name: 'Accept', exact: true }).click()
    const start = page.getByRole('button', { name: 'Log set by set' })
    await expect(start).toBeVisible()
    const proposal = (await (await page.request.get(`${API}/planning/proposals?limit=1`)).json() as {
      id: string; items: { group: { exercise_name: string }; load_kg: number | null; target_reps: number; sets: number }[]
    }[])[0]
    await start.click()

    // The first exercise with its target. Nothing is recorded or sent by opening it.
    const [first] = proposal.items
    await expect(page.getByRole('heading', { name: first.group.exercise_name, level: 2 })).toBeVisible()
    await expect(page.getByText(`1 of ${proposal.items.length}`, { exact: true })).toBeVisible()
    await expect(page.getByText('Target', { exact: true })).toBeVisible()
    await expect(line(page)).toHaveText('Nothing recorded yet.')
    await expectPhoneLayout(page)
    const id = idOf(page)
    created.push(id)
    expect((await page.request.get(`${API}/workouts/${id}`)).status()).toBe(404)

    // A set as planned takes one tap, and its RIR stays empty.
    await saveButton(page, 1).click()
    await onServer(page)
    let workout = await stored(page.request, id)
    expect([workout.status, workout.performed_on]).toEqual(['draft', today])
    expect(workout.exercises.map((entry) => entry.exercise_name)).toEqual(proposal.items.map((item) => item.group.exercise_name))
    expect(setsOf(workout)).toEqual([[first.load_kg, first.target_reps, null]])

    // Buttons change the values; more than 4 is reached by halves, up to 10.
    await page.getByRole('button', { name: 'More: Load (kg)' }).click()
    await page.getByRole('button', { name: 'Less: Repetitions' }).click()
    const four = page.getByRole('button', { name: 'RIR 4', exact: true })
    await expect(four).toHaveText('4')
    await four.click()
    await expect(page.getByText('RIR 4 is recorded')).toBeVisible()
    const half = page.getByRole('button', { name: 'Half a repetition more' })
    for (let value = 4.5; value <= 10; value += 0.5) {
      await half.click()
      await expect(page.getByText(`RIR ${value} is recorded`, { exact: true })).toBeVisible()
    }
    await expect(half).toBeDisabled()
    await expect(four).toHaveAttribute('aria-pressed', 'false')
    await four.click()
    await half.click()
    await saveButton(page, 2).click()
    await expect(page.getByText('RIR not recorded', { exact: true })).toBeVisible()
    await expect.poll(async () => setsOf(await stored(page.request, id))[1]?.slice(1)).toEqual([first.target_reps - 1, 4.5])

    // Correcting keeps the set, and a removed one disappears.
    await page.getByRole('button', { name: /^Correct set 1:/ }).click()
    await page.getByLabel('Repetitions', { exact: true }).fill('12')
    await page.getByRole('button', { name: 'RIR 1', exact: true }).click()
    await page.getByRole('button', { name: 'Save correction' }).click()
    await expect(page.getByRole('button', { name: /^Correct set 1:.* × 12 · RIR 1$/ })).toBeVisible()
    await page.getByRole('button', { name: /^Correct set 2:/ }).click()
    await page.getByRole('button', { name: 'Remove set' }).click()
    await expect.poll(async () => setsOf(await stored(page.request, id))).toEqual([[first.load_kg, 12, 1]])

    // A substitute takes the place of an exercise without a set.
    await page.getByRole('button', { name: 'Next', exact: true }).click()
    const second = proposal.items[1].group.exercise_name
    await expect(page.getByRole('heading', { name: second, level: 2 })).toBeVisible()
    await page.getByText('Change exercise', { exact: true }).click()
    const swap = page.getByRole('button', { name: /^Train .* instead$/ }).first()
    const substitute = /^Train (.*) instead$/.exec((await swap.getAttribute('aria-label'))!)![1]
    await swap.click()
    await expect(page.getByRole('heading', { name: substitute, level: 2 })).toBeVisible()
    await expectPhoneLayout(page)
    const load = page.getByLabel(/^Load/)
    if (await load.count() && await load.inputValue() === '') await load.fill('20')
    await saveButton(page, 1).click()
    await onServer(page)

    await page.getByRole('button', { name: 'Finish', exact: true }).first().click()
    await expect(page.getByText(/^Not trained, left out of the workout:/)).toBeVisible()
    await expectPhoneLayout(page)
    await page.getByLabel('Workout name').fill(`Synthetic proposal (${label})`)
    await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
    await expect(page.getByText('It is saved on the server and part of your history.')).toBeVisible()
    workout = await stored(page.request, id)
    expect([workout.title, workout.status, workout.exercises.map((entry) => entry.exercise_name)])
      .toEqual([`Synthetic proposal (${label})`, 'completed', [first.group.exercise_name, substitute]])
    const followed = await (await page.request.get(`${API}/planning/proposals/${proposal.id}`)).json() as {
      outcome: { workout_id: string; trained: number; substituted: number }
    }
    expect([followed.outcome.workout_id, followed.outcome.trained, followed.outcome.substituted]).toEqual([id, 1, 1])
    expect(await page.evaluate(() => Object.keys(localStorage).filter((key) => key.startsWith('ast.workout.')))).toEqual([])
  } finally {
    await remove(page.request, created)
  }
})

test('the last workout becomes the plan of a new one', async ({ page }, testInfo) => {
  const label = runLabel(testInfo)
  const title = `Synthetic last workout (${label})`
  const created: string[] = []
  try {
    created.push(await addWorkout(page.request, title, dayOf(testInfo, 10, 20), { [bench]: [[80, 8], [80, 7], [75, 9]] }))
    await page.goto('/#/train')
    const card = page.getByRole('region', { name: 'Last workout' })
    await expect(card.getByText(title, { exact: true })).toBeVisible()
    await card.getByRole('button', { name: 'Repeat the last workout' }).click()
    await expect(page.getByText(/^80 kg × 8, 7 · 75 kg × 9/)).toBeVisible()
    created.push(idOf(page))
    for (const [number, weight, repetitions] of [[1, '80', '8'], [2, '80', '7'], [3, '75', '9']] as const) {
      await expect(page.getByLabel('Load (kg)', { exact: true })).toHaveValue(weight)
      await expect(page.getByLabel('Repetitions', { exact: true })).toHaveValue(repetitions)
      await saveButton(page, number).click()
    }
    await expect(page.getByText('All planned sets are done.')).toBeVisible()
    await onServer(page)
    const workout = await stored(page.request, idOf(page))
    expect(setsOf(workout)).toEqual([[80, 8, null], [80, 7, null], [75, 9, null]])
    expect(workout.exercises[0].notes).toBeNull()
  } finally {
    await remove(page.request, created)
  }
})

test('sets survive a lost connection and are sent once', async ({ page, context }) => {
  const id = await startEmpty(page)
  try {
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await onServer(page)

    await context.setOffline(true)
    await saveButton(page, 2).click()
    await expect(line(page)).toHaveText(/^Saved on this device, \d\d:\d\d\. No connection: it is sent when the connection returns\.$/)
    await saveButton(page, 3).click()
    // Another exercise comes from the catalog kept on the device.
    await page.getByText('Change exercise', { exact: true }).click()
    await page.getByLabel('Search exercises').fill('pull-up')
    await expect(page.getByText('No connection. These exercises are kept on this device.')).toBeVisible()
    await page.getByRole('button', { name: 'Pull-Up', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Pull-Up', level: 2 })).toBeVisible()
    await page.getByLabel('Repetitions', { exact: true }).fill('5')
    await saveButton(page, 1).click()
    await expect(line(page)).toContainText('No connection')
    expect(setsOf(await stored(page.request, id))).toHaveLength(1)

    await context.setOffline(false)
    await onServer(page)
    const workout = await stored(page.request, id)
    expect(workout.exercises.map((entry) => [entry.exercise_name, entry.sets.length])).toEqual([[bench, 3], ['Pull-Up', 1]])
  } finally {
    await context.setOffline(false)
    await remove(page.request, [id])
  }
})

test('an answer that got lost neither repeats a set nor asks', async ({ page }) => {
  const id = await startEmpty(page)
  const count = async () => (await (await page.request.get(`${API}/workouts`)).json() as unknown[]).length
  const before = await count()
  let lost = 0
  // The server stores the first two requests, and the page never hears of it.
  await page.route(/\/api\/v1\/workouts(\/[0-9a-f-]+)?$/, async (route) => {
    if (route.request().method() === 'GET' || lost >= 2) return route.continue()
    lost += 1
    await route.fetch()
    return route.abort('connectionreset')
  })
  try {
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await expect(line(page)).toContainText('The server does not answer; AST keeps trying.')
    await saveButton(page, 2).click()
    await onServer(page)
    expect(lost).toBe(2)
    await expect(page.getByRole('region', { name: 'Two versions of this workout' })).toHaveCount(0)
    expect(setsOf(await stored(page.request, id))).toEqual([[60, 10, null], [60, 10, null]])
    expect(await count()).toBe(before + 1)
  } finally {
    await remove(page.request, [id])
  }
})

test('a closed or reloaded tab loses neither sets nor typed values', async ({ page, context }) => {
  const id = await startEmpty(page)
  // Nothing reaches the server, so everything below comes from the device.
  await context.route(/\/api\/v1\/workouts/, (route) => route.abort())
  await enter(page, '62,5', '8')
  await saveButton(page, 1).click()
  await page.close()

  const second = await context.newPage()
  try {
    await second.goto('/#/train')
    await expect(second.getByRole('region', { name: 'On this device' }).getByText('1 set', { exact: true })).toBeVisible()
    await second.getByRole('link', { name: /^Continue / }).click()
    await expect(second.getByRole('button', { name: 'Correct set 1: 62.5 kg × 8' })).toBeVisible()
    await enter(second, '65', '6')
    await second.getByRole('button', { name: 'RIR 2', exact: true }).click()
    await second.reload()
    await expect(second.getByLabel('Load (kg)', { exact: true })).toHaveValue('65')
    await expect(second.getByRole('button', { name: 'RIR 2', exact: true })).toHaveAttribute('aria-pressed', 'true')
    await expect(saveButton(second, 2)).toBeVisible()
    await context.unroute(/\/api\/v1\/workouts/)
    await second.reload()
    await onServer(second)
    // Typed values are not a set.
    expect(setsOf(await stored(second.request, id))).toEqual([[62.5, 8, null]])
  } finally {
    await remove(second.request, [id])
  }
})

test('a double tap and two tabs record every set once', async ({ page, context }) => {
  const id = await startEmpty(page)
  const other = await context.newPage()
  await other.addInitScript(() => {
    window.addEventListener('storage', (event) => {
      if ((window as unknown as { deaf?: boolean }).deaf) event.stopImmediatePropagation()
    }, true)
  })
  try {
    await enter(page, '60', '10')
    await saveButton(page, 1).dblclick()
    await expect(page.getByRole('button', { name: /^Correct set/ })).toHaveCount(1)
    await expect(saveButton(page, 2)).toBeVisible()

    await other.goto(`/#/train/${id}`)
    await expect(saveButton(other, 2)).toBeVisible()
    await saveButton(other, 2).click()
    await expect(saveButton(page, 3)).toBeVisible()
    await expect(saveButton(other, 3)).toBeVisible()
    // The same button in two tabs, before the second one hears of the first: only one set is added.
    await other.evaluate(() => { (window as unknown as { deaf: boolean }).deaf = true })
    await saveButton(page, 3).click()
    await expect(saveButton(page, 4)).toBeVisible()
    await expect(saveButton(other, 3)).toBeVisible()
    await saveButton(other, 3).click()
    await expect(saveButton(other, 4)).toBeVisible()
    await onServer(page)
    await onServer(other)
    const workout = await stored(page.request, id)
    expect(workout.exercises[0].sets).toHaveLength(3)
    expect(new Set(workout.exercises[0].sets.map((set) => set.id)).size).toBe(3)
  } finally {
    await remove(page.request, [id])
  }
})

async function startConflict(page: Page, context: BrowserContext) {
  const id = await startEmpty(page)
  await enter(page, '60', '10')
  await saveButton(page, 1).click()
  await onServer(page)
  await context.setOffline(true)
  await saveButton(page, 2).click()
  await expect(line(page)).toContainText('No connection')
  return id
}

test('two different versions are shown, and the chosen one stays', async ({ page, context }) => {
  const created: string[] = []
  try {
    for (const choice of ['device', 'server'] as const) {
      const id = await startConflict(page, context)
      created.push(id)
      await editOnServer(page.request, id, (workout) => { workout.exercises[0].sets[0].repetitions = 12 })
      await context.setOffline(false)
      const panel = page.getByRole('region', { name: 'Two versions of this workout' })
      await expect(panel).toBeVisible()
      await expect(line(page)).toContainText('The server has another version: choose one.')
      const row = panel.getByRole('region', { name: bench })
      await expect(row.getByText('60 kg × 10')).toHaveCount(2)
      await expect(row.getByText('60 kg × 12 · RIR')).toHaveCount(0)
      await expect(row.getByText('60 kg × 12')).toHaveCount(1)
      await expectPhoneLayout(page)
      // The question waits, also after a reload and with a new set, and nothing is overwritten.
      await page.reload()
      await expect(panel).toBeVisible()
      expect(setsOf(await stored(page.request, id))).toEqual([[60, 12, null]])
      await page.goto('/#/')
      await expect(page.getByText('A workout on this device differs from the server.')).toBeVisible()
      await page.getByRole('link', { name: 'Show', exact: true }).click()

      await panel.getByRole('button', { name: `Keep the version of ${choice === 'device' ? 'this device' : 'the server'}` }).click()
      await expect(panel).toHaveCount(0)
      await onServer(page)
      const expected = choice === 'device' ? [[60, 10, null], [60, 10, null]] : [[60, 12, null]]
      expect(setsOf(await stored(page.request, id))).toEqual(expected)
      await expect(page.getByRole('button', { name: /^Correct set/ })).toHaveCount(expected.length)
    }
  } finally {
    await context.setOffline(false)
    await remove(page.request, created)
  }
})

test('a workout deleted elsewhere is a question while the device has unsent sets', async ({ page, context }) => {
  const created: string[] = []
  try {
    for (const button of ['Save it again', 'Delete it here too']) {
      const id = await startConflict(page, context)
      created.push(id)
      await page.request.delete(`${API}/workouts/${id}`)
      await context.setOffline(false)
      await expect(page.getByText('This workout was deleted on the server')).toBeVisible()
      await page.getByRole('button', { name: button, exact: true }).click()
      if (button === 'Save it again') {
        await onServer(page)
        expect(setsOf(await stored(page.request, id))).toHaveLength(2)
      } else {
        await expect(page.getByText('Workout not found.')).toBeVisible()
      }
    }
  } finally {
    await context.setOffline(false)
    await remove(page.request, created)
  }
})

test('the workout form and the screen work on the same workout', async ({ page }, testInfo) => {
  const title = `Synthetic shared draft (${runLabel(testInfo)})`
  const created: string[] = []
  try {
    created.push(await addWorkout(page.request, title, dayOf(testInfo, 20, 3), { [bench]: [[70, 8]] }, 'draft'))
    await page.goto('/#/history')
    const row = page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: title, exact: true }) })
    await row.getByRole('link', { name: 'Log set by set' }).click()
    await expect(page.getByRole('button', { name: 'Correct set 1: 70 kg × 8 · RIR 1' })).toBeVisible()
    await saveButton(page, 2).click()
    await onServer(page)
    await expectPhoneLayout(page)

    await page.getByText('Workout', { exact: true }).click()
    await page.getByRole('link', { name: 'Open in the workout form' }).click()
    const reps = page.getByRole('spinbutton', { name: 'Reps', exact: true })
    await expect(reps).toHaveCount(2)
    await reps.nth(1).fill('5')
    await page.getByRole('button', { name: 'Save draft', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Training history' })).toBeVisible()
    // Without unsent sets the newer version is simply shown.
    await page.goto(`/#/train/${created[0]}`)
    await expect(page.getByRole('button', { name: 'Correct set 2: 70 kg × 5' })).toBeVisible()
    await expect(page.getByRole('region', { name: 'Two versions of this workout' })).toHaveCount(0)
  } finally {
    await remove(page.request, created)
  }
})

test('a workout finished without a connection waits and is sent from any page', async ({ page, context }) => {
  const id = await startEmpty(page)
  try {
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await onServer(page)
    await context.setOffline(true)
    await page.getByRole('button', { name: 'Finish', exact: true }).first().click()
    await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
    await expect(page.getByText('It stays on this device until the server has it.')).toBeVisible()
    await expect(line(page)).toContainText('No connection')

    await page.getByRole('link', { name: 'Training history' }).click()
    await expect(page.getByText('A workout on this device is not on the server yet.')).toBeVisible()
    expect((await stored(page.request, id)).status).toBe('draft')
    await context.setOffline(false)
    await expect(page.getByText('A workout on this device is not on the server yet.')).toHaveCount(0)
    await expect.poll(async () => (await stored(page.request, id)).status).toBe('completed')
    await page.goto(`/#/train/${id}`)
    await expect(page.getByText('It is saved on the server and part of your history.')).toBeVisible()
  } finally {
    await context.setOffline(false)
    await remove(page.request, [id])
  }
})

test('an empty workout starts and grows without a connection', async ({ page, context }) => {
  const id = await startEmpty(page)
  try {
    await page.goto('/#/train')
    const start = page.getByRole('button', { name: 'Start empty', exact: true })
    await expect(start).toBeVisible()
    await context.setOffline(true)
    await start.click()
    await expect(page).toHaveURL(/#\/train\/[0-9a-f-]+$/)
    const second = idOf(page)
    expect(second).not.toBe(id)
    await page.getByLabel('Search exercises').fill('barbell bench')
    await page.getByRole('button', { name: bench, exact: true }).click()
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await expect(line(page)).toContainText('No connection')
    await context.setOffline(false)
    await onServer(page)
    expect(setsOf(await stored(page.request, second))).toEqual([[60, 10, null]])
    await remove(page.request, [second])
  } finally {
    await context.setOffline(false)
  }
})

test('equipment without entries says that a separate group starts', async ({ page }, testInfo) => {
  const past = await page.request.post(`${API}/workouts`, { data: {
    title: `Synthetic past (${runLabel(testInfo)})`, performed_on: '1950-05-01', status: 'completed',
    exercises: [{
      exercise_id: (await catalogIds(page.request)).get(bench)!.id, loading_convention: 'total', execution: 'bilateral',
      sets: [{ set_type: 'working', status: 'completed', weight_kg: 60, repetitions: 5 }],
    }],
  } })
  expect(past.status()).toBe(201)
  const device = await page.request.post(`${API}/equipment`, { data: { name: `Synthetic train bench (${runLabel(testInfo)})` } })
  expect(device.status()).toBe(201)
  const id = await startEmpty(page)
  await page.getByText('Equipment, note and discomfort', { exact: true }).click()
  const note = page.locator('.comparison-note')
  await expect(note).toBeEmpty()
  await page.getByRole('combobox', { name: 'Equipment', exact: true }).selectOption((await device.json()).id)
  await expect(note).toContainText('This starts a separate comparison group')
  await expect(note).toContainText(/Your \d+ earlier entr(y|ies) of this exercise/)
  await remove(page.request, [id, (await past.json()).id])
})

test('a page that cannot load without a connection leaves the workout alone', async ({ page, context }) => {
  const id = await startEmpty(page)
  try {
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await onServer(page)
    await context.setOffline(true)
    await page.evaluate(() => { window.location.hash = '#/goals' })
    await expect(page.getByRole('heading', { name: 'This page could not be loaded' })).toBeVisible()
    await page.evaluate((to) => { window.location.hash = `#/train/${to}` }, id)
    await saveButton(page, 2).click()
    await expect(line(page)).toContainText('No connection')
    await context.setOffline(false)
    await onServer(page)
    expect(setsOf(await stored(page.request, id))).toHaveLength(2)
  } finally {
    await context.setOffline(false)
    await remove(page.request, [id])
  }
})

test('a workout of the demo is neither sent to another database nor lost', async ({ page }) => {
  const id = await startEmpty(page)
  // The answers of another database at the same address: it refuses the log of this workout.
  const other = /\/api\/v1\/workouts(\/[0-9a-f-]+)?$/
  await page.route(other, (route) => route.request().headers()['x-ast-log']
    ? route.continue({ headers: { ...route.request().headers(), 'x-ast-log': '00000000-0000-4000-8000-00000000000f' } })
    : route.continue())
  try {
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await expect(line(page)).toContainText('It belongs to another training log')
    expect((await page.request.get(`${API}/workouts/${id}`)).status()).toBe(404)
    await page.goto('/#/train')
    await expect(page.getByRole('region', { name: 'On this device' }).getByText('another training log')).toBeVisible()
    // The database of the workout runs again.
    await page.unroute(other)
    await page.reload()
    await expect.poll(async () => (await page.request.get(`${API}/workouts/${id}`)).status()).toBe(200)
    expect(setsOf(await stored(page.request, id))).toEqual([[60, 10, null]])
  } finally {
    await remove(page.request, [id])
  }
})

test('cleared browser storage does not take an open workout away', async ({ page, context }) => {
  const id = await startEmpty(page)
  try {
    await context.setOffline(true)
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await expect(line(page)).toContainText('No connection')
    await page.evaluate(() => localStorage.clear())
    await saveButton(page, 2).click()
    await expect(page.getByRole('button', { name: /^Correct set/ })).toHaveCount(2)
    await context.setOffline(false)
    await onServer(page)
    expect(setsOf(await stored(page.request, id))).toHaveLength(2)
  } finally {
    await context.setOffline(false)
    await remove(page.request, [id])
  }
})

test('a workout opened on one day and trained on another belongs to the second', async ({ page }, testInfo) => {
  const [monday, wednesday] = [dayOf(testInfo, 30, 5), dayOf(testInfo, 30, 7)]
  await page.clock.setFixedTime(new Date(`${monday}T18:00:00`))
  const id = await startEmpty(page)
  try {
    await page.clock.setFixedTime(new Date(`${wednesday}T23:58:00`))
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await onServer(page)
    expect((await stored(page.request, id)).performed_on).toBe(wednesday)
    // After midnight the training goes on, and it keeps its day.
    await page.clock.setFixedTime(new Date(`${dayOf(testInfo, 30, 8)}T00:10:00`))
    await page.clock.runFor(1000)
    await saveButton(page, 2).click()
    await expect.poll(async () => setsOf(await stored(page.request, id)).length).toBe(2)
    expect((await stored(page.request, id)).performed_on).toBe(wednesday)
  } finally {
    await remove(page.request, [id])
  }
})

test('the list of workouts on this device forgets a workout that the workout form finished', async ({ page }) => {
  const id = await startEmpty(page)
  try {
    await enter(page, '60', '10')
    await saveButton(page, 1).click()
    await onServer(page)
    await page.evaluate((to) => { window.location.hash = `#/workouts/${to}` }, id)
    await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Training history' })).toBeVisible()
    await page.evaluate(() => { window.location.hash = '#/train' })
    await expect(page.getByRole('button', { name: 'Start empty', exact: true })).toBeVisible()
    await expect(page.getByRole('region', { name: 'On this device' })).toHaveCount(0)
  } finally {
    await remove(page.request, [id])
  }
})

test('the dashboard leads a phone to the workout screen and a desktop to the proposal and the notebook', async ({ page }) => {
  await page.goto('/#/')
  const links = page.locator('.workout-hero .button')
  const narrow = ['Log set by set', 'Enter workout', 'Import notebook', 'Open and print']
  const wide = ['Open and print', 'Import notebook', 'Enter workout', 'Log set by set']
  const main = page.locator('.workout-hero .button.primary')
  const phone = page.viewportSize()!.width < 896
  await expect(links).toHaveText(phone ? narrow : wide)
  await expect(main).toHaveText(phone ? narrow.slice(0, 1) : wide.slice(0, 2))
  await page.setViewportSize(phone ? { width: 1280, height: 800 } : { width: 390, height: 844 })
  await expect(links).toHaveText(phone ? wide : narrow)
  await expect(main).toHaveText(phone ? wide.slice(0, 2) : narrow.slice(0, 1))
})

test('wrong values are explained, and a started workout can be discarded', async ({ page }) => {
  const id = await startEmpty(page)
  await saveButton(page, 1).click()
  await expect(page.getByRole('alert')).toHaveText('Enter the load in kilograms, for example 82.5.')
  await enter(page, '60', '0')
  await saveButton(page, 1).click()
  await expect(page.getByRole('alert')).toHaveText('Enter the repetitions as a whole number, at least 1.')
  // A key on the keypad never saves a set.
  await page.getByLabel('Repetitions', { exact: true }).fill('9')
  await page.getByLabel('Repetitions', { exact: true }).press('Enter')
  await expect(line(page)).toHaveText('Nothing recorded yet.')
  await saveButton(page, 1).click()
  await onServer(page)

  await page.getByText('Workout', { exact: true }).click()
  await page.getByRole('button', { name: 'Discard workout', exact: true }).click()
  await expect(page.getByRole('dialog').getByRole('button', { name: 'Cancel', exact: true })).toBeFocused()
  await page.getByRole('dialog').getByRole('button', { name: 'Discard workout', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Log set by set', level: 1 })).toBeVisible()
  await expect(page.getByRole('region', { name: 'On this device' })).toHaveCount(0)
  expect((await page.request.get(`${API}/workouts/${id}`)).status()).toBe(404)
})
