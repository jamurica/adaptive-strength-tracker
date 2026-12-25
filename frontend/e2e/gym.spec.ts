import { expect, test } from '@playwright/test'
import type { Page, TestInfo } from '@playwright/test'
import { ownExercise, removeWorkouts, runLabel, runSlot } from './isolation'

// Synthetic gyms: the gym is chosen once for a workout, and the equipment used there is suggested or asked about.
const API = '/api/v1'
const BENCH = 'Barbell Bench Press'
const SQUAT = 'Barbell Back Squat'

interface Device { id: string; name: string; gym_id: string }
interface Saved { id: string; title: string; revision: number; exercises: { equipment_id: string | null; loading_convention: string }[] }

/** Each execution has its own past year. */
const pastYear = (testInfo: TestInfo) => 1960 + runSlot(testInfo)

test.afterEach(async ({ request }, testInfo) => {
  await removeWorkouts(request, ({ title, performed_on }) =>
    title.endsWith(`, ${runLabel(testInfo)})`) || performed_on.startsWith(String(pastYear(testInfo))))
})

/** Two gyms. The bench press was done on two benches in the first one, everything else on one device. */
async function twoGyms(page: Page, testInfo: TestInfo, use: string) {
  const label = `${use}, ${runLabel(testInfo)}`
  const names = { north: `Synthetic North (${label})`, south: `Synthetic South (${label})` }
  const post = async <T>(path: string, data: object) => {
    const response = await page.request.post(API + path, { data })
    expect(response.status(), await response.text()).toBe(201)
    return await response.json() as T
  }
  const catalog = await (await page.request.get(`${API}/exercises`, { params: { limit: 200 } })).json() as { id: string; canonical_name: string }[]
  const exercise = (name: string) => catalog.find((item) => item.canonical_name === name)!.id
  const device = (name: string, gym: string, loading_convention: string) =>
    post<Device>('/equipment', { name: `${name} (${label})`, gym_name: gym, loading_convention, execution: 'bilateral' })
  const benchA = await device('Bench A', names.north, 'total')
  const benchB = await device('Bench B', names.north, 'per_side')
  const rack = await device('Rack', names.north, 'total')
  const southBench = await device('South bench', names.south, 'total')
  const year = pastYear(testInfo)
  const done = (day: number, name: string, equipment: Device) => post('/workouts', {
    title: `Synthetic gym day (${label})`, performed_on: `${year}-03-0${day}`, status: 'completed',
    exercises: [{
      exercise_id: exercise(name), equipment_id: equipment.id, loading_convention: 'total', execution: 'bilateral',
      sets: [{ set_type: 'working', status: 'completed', weight_kg: 60, repetitions: 5 }],
    }],
  })
  await done(1, BENCH, benchA)
  await done(2, BENCH, benchB)
  await done(3, SQUAT, rack)
  await done(4, BENCH, southBench)
  return { ...names, benchA, benchB, rack, southBench, year, label }
}

const gym = (page: Page) => page.getByRole('combobox', { name: 'Gym', exact: true })
const card = (page: Page, name: string) => page.locator('.exercise-editor').filter({ has: page.getByRole('heading', { name, exact: true }) })
const equipment = (page: Page, name: string) => card(page, name).getByRole('combobox', { name: 'Equipment', exact: true })
const question = (page: Page, gymName: string) => page.getByRole('group', { name: `Which equipment did you use at ${gymName}?`, exact: true })

async function pick(page: Page, name: string) {
  await page.getByLabel('Search exercises', { exact: true }).fill(name)
  await page.getByRole('button', { name, exact: true }).click()
}

async function typeSets(page: Page, name: string, text: string) {
  const field = card(page, name).getByRole('textbox', { name: 'Quick entry', exact: true })
  await field.fill(text)
  await field.press('Control+Enter')
  await expect(card(page, name).getByRole('spinbutton', { name: 'Reps', exact: true }).first()).toBeVisible()
}

async function saved(page: Page, title: string) {
  const all = await (await page.request.get(`${API}/workouts`)).json() as Saved[]
  const found = all.filter((item) => item.title === title)
  expect(found).toHaveLength(1)
  return await (await page.request.get(`${API}/workouts/${found[0].id}`)).json() as Saved
}

test('the gym fills in the equipment, asks when there were several, and keeps an own choice', async ({ page }, testInfo) => {
  const { north, south, benchA, rack, label } = await twoGyms(page, testInfo, 'form')
  const title = `Synthetic gym workout (${label})`
  await page.goto('/#/workouts/new')
  await page.getByLabel('Workout name', { exact: true }).fill(title)
  await gym(page).selectOption({ label: north })

  // One device at this gym: filled in, marked, and with its place first in the list.
  await pick(page, SQUAT)
  await expect(equipment(page, SQUAT)).toHaveValue(rack.id)
  await expect(card(page, SQUAT)).toContainText('Suggested')
  await expect(equipment(page, SQUAT).locator('optgroup').first()).toHaveAttribute('label', north)
  await typeSets(page, SQUAT, '100x5(2)')

  // Two devices: a question, the last used first. Unanswered it stops finishing, but not a draft.
  await pick(page, BENCH)
  await expect(equipment(page, BENCH)).toHaveValue('')
  const answers = question(page, north).getByRole('button')
  await expect(answers).toHaveCount(3)
  await expect(answers.nth(0)).toContainText('Bench B')
  await expect(answers.nth(1)).toContainText('Bench A')
  if (testInfo.project.name === 'desktop') await expect(answers.nth(0)).toBeFocused()
  await typeSets(page, BENCH, '80x8, 7')
  await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText(`Choose the equipment for ${BENCH} first`)
  await expect(answers.nth(0)).toBeFocused()

  // The sets were typed as total load. Bench B is loaded per side, which the answer and the hint say.
  await expect(answers.nth(0)).toContainText('Per side')
  await answers.nth(0).click()
  await expect(question(page, north)).toHaveCount(0)
  await expect(card(page, BENCH)).toContainText('the sets were entered as “Total load”')
  await equipment(page, BENCH).selectOption(benchA.id)
  await expect(card(page, BENCH)).not.toContainText('were entered as')

  // Another gym: the suggestion goes, the own choice stays and says where it is.
  await gym(page).selectOption({ label: south })
  await expect(equipment(page, SQUAT)).toHaveValue('')
  await expect(card(page, SQUAT)).toContainText('No equipment recorded for this exercise')
  await expect(equipment(page, BENCH)).toHaveValue(benchA.id)
  await expect(card(page, BENCH)).toContainText(`This equipment is at ${north}, not at ${south}.`)
  await gym(page).selectOption({ label: north })
  await expect(equipment(page, SQUAT)).toHaveValue(rack.id)

  await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
  await expect(page.getByRole('region', { name: 'After this workout', exact: true })).toBeVisible()
  const stored = await saved(page, title)
  expect(stored.exercises.map((entry) => entry.equipment_id)).toEqual([rack.id, benchA.id])

  // A saved workout shows the gym of its equipment. Choosing another one changes nothing in it.
  await page.goto(`/#/workouts/${stored.id}`)
  await expect(gym(page).locator('option:checked')).toHaveText(north)
  await gym(page).selectOption({ label: south })
  await expect(equipment(page, SQUAT)).toHaveValue(rack.id)
  await expect(question(page, south)).toHaveCount(0)
  await page.getByRole('button', { name: 'Save changes', exact: true }).click()
  await expect(page).toHaveURL(/#\/history$/)
  expect((await saved(page, title)).exercises).toEqual(stored.exercises)
})

test('an unanswered question does not stop a draft, and an old entry without equipment is left alone', async ({ page }, testInfo) => {
  const { north, south, label } = await twoGyms(page, testInfo, 'draft')
  const title = `Synthetic open question (${label})`
  await page.goto('/#/workouts/new')
  await page.getByLabel('Workout name', { exact: true }).fill(title)
  // Without a gym nothing is suggested or asked.
  await pick(page, BENCH)
  await expect(page.locator('.equipment-question')).toHaveCount(0)
  await typeSets(page, BENCH, '80x8')
  await gym(page).selectOption({ label: north })
  await expect(question(page, north)).toBeVisible()
  await page.getByRole('button', { name: 'Save draft', exact: true }).click()
  await expect(page).toHaveURL(/#\/history$/)
  const draft = await saved(page, title)
  expect(draft.exercises[0].equipment_id).toBeNull()

  // The draft can still be asked about. "No equipment" is an answer, and the finished workout is not asked again.
  await page.goto(`/#/workouts/${draft.id}`)
  await gym(page).selectOption({ label: north })
  await question(page, north).getByRole('button', { name: 'No equipment', exact: true }).click()
  await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
  await expect(page.getByRole('region', { name: 'After this workout', exact: true })).toBeVisible()
  await page.goto(`/#/workouts/${draft.id}`)
  await gym(page).selectOption({ label: south })
  await expect(equipment(page, BENCH)).toHaveValue('')
  await expect(page.locator('.equipment-question')).toHaveCount(0)
})

test('the import takes one gym for the text and waits for the answers', async ({ page }, testInfo) => {
  const { north, south, benchA, rack, southBench, year } = await twoGyms(page, testInfo, 'import')
  await page.goto('/#/history/notebook')
  await page.getByRole('spinbutton', { name: 'Year', exact: true }).fill(String(year))
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill([
    '05.06', 'Bench press 80x8, 7', 'Back squat 100x5', '06.06 Synthetic push day', 'Bench press 82.5x5',
  ].join('\n'))
  const run = page.locator('.notebook-actions button')
  await expect(run).toHaveText('Import 2 workouts')
  await expect(run).toBeEnabled()

  await gym(page).first().selectOption({ label: north })
  await expect(page.getByText('Equipment to choose for 1 exercise.', { exact: true })).toBeVisible()
  await expect(run).toBeDisabled()
  await expect(page.getByRole('combobox', { name: `Equipment for Back squat · ${north}`, exact: true })).toHaveValue(rack.id)
  await question(page, north).getByRole('button', { name: /^Bench A/ }).click()
  await expect(question(page, north).getByRole('button', { name: /^Bench A/ })).toHaveAttribute('aria-pressed', 'true')
  await expect(run).toBeEnabled()

  // Words on the date line that are no gym are named, not replaced. The gym can be chosen there.
  const second = page.locator('.notebook-workout').nth(1)
  await expect(second).toContainText('“Synthetic push day” on the date line is none of your gyms')
  await second.getByRole('combobox', { name: 'Gym', exact: true }).selectOption({ label: south })
  await expect(page.getByRole('combobox', { name: `Equipment for Bench press · ${south}`, exact: true })).toHaveValue(southBench.id)
  await expect(second.getByRole('heading', { level: 3 })).toContainText('Synthetic push day')

  await expect(run).toBeEnabled()
  await run.click()
  await expect(page.getByRole('region', { name: 'After this workout', exact: true }).first()).toBeVisible()
  // The chosen gym names a workout that had no name, as on the date line.
  expect((await saved(page, north)).exercises.map((entry) => entry.equipment_id)).toEqual([benchA.id, rack.id])
  const all = await (await page.request.get(`${API}/workouts`)).json() as (Saved & { performed_on: string })[]
  const pushDay = all.find((item) => item.title === 'Synthetic push day' && item.performed_on === `${year}-06-06`)!
  const entries = await (await page.request.get(`${API}/workouts/${pushDay.id}`)).json() as Saved
  expect(entries.exercises.map((entry) => entry.equipment_id)).toEqual([southBench.id])
})

/** A history without equipment, except for two older entries on one device. Nothing else is recorded for the exercise. */
async function withoutEquipment(page: Page, testInfo: TestInfo, use: string) {
  const label = `${use}, ${runLabel(testInfo)}`
  const north = `Synthetic North (${label})`
  const post = async <T>(path: string, data: object) => {
    const response = await page.request.post(API + path, { data })
    expect(response.status(), await response.text()).toBe(201)
    return await response.json() as T
  }
  const { name, id } = await ownExercise(page.request, testInfo, `${use} press`)
  const device = (title: string) => post<Device>('/equipment', { name: `${title} (${label})`, gym_name: north, loading_convention: 'total', execution: 'bilateral' })
  const used = await device('Used press')
  const fresh = await device('New press')
  const year = pastYear(testInfo)
  for (const [day, equipment_id] of [[1, used.id], [2, used.id], [3, null], [4, null], [5, null]] as const) {
    await post('/workouts', {
      title: `Synthetic past day (${label})`, performed_on: `${year}-04-0${day}`, status: 'completed',
      exercises: [{
        exercise_id: id, equipment_id, loading_convention: 'total', execution: 'bilateral',
        sets: [{ set_type: 'working', status: 'completed', weight_kg: 60, repetitions: 5 }],
      }],
    })
  }
  return { name, north, used, fresh, year, label }
}

test('a history without equipment is not left without a word', async ({ page }, testInfo) => {
  const { name, north, used, fresh, label } = await withoutEquipment(page, testInfo, 'groups')
  const title = `Synthetic groups (${label})`
  await page.goto('/#/workouts/new')
  await page.getByLabel('Workout name', { exact: true }).fill(title)
  await pick(page, name)
  await typeSets(page, name, '62.5x5')
  const note = card(page, name).locator('.comparison-note')
  await expect(note).toBeEmpty()

  // The device was used here, but not last: it is offered, not filled in, and it does not stop anything.
  await gym(page).selectOption({ label: north })
  await expect(card(page, name)).toContainText(`You used ${used.name} here`)
  await expect(card(page, name)).toContainText('would move the exercise to another comparison group')
  await expect(equipment(page, name)).toHaveValue('')
  await expect(page.locator('.equipment-question')).toHaveCount(0)

  // Equipment without any entry starts a group, and the form says how much stays behind.
  await equipment(page, name).selectOption(fresh.id)
  await expect(note).toContainText('This starts a separate comparison group')
  await expect(note).toContainText('Your 5 earlier entries of this exercise (3 without equipment)')
  await equipment(page, name).selectOption('')
  await expect(note).toBeEmpty()
  await equipment(page, name).selectOption(used.id)
  await expect(note).toHaveText('Goes on with 2 earlier entries on this equipment. Your 3 entries without equipment are a separate comparison group.')
  await equipment(page, name).selectOption('')

  // Finished at this gym without an answer: the results stay in the group they were in.
  await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
  await expect(page.getByRole('region', { name: 'After this workout', exact: true })).toBeVisible()
  const stored = await saved(page, title)
  expect(stored.exercises[0].equipment_id).toBeNull()
  // The saved entry itself is not an earlier one.
  await page.goto(`/#/workouts/${stored.id}`)
  await equipment(page, name).selectOption(fresh.id)
  await expect(note).toContainText('(3 without equipment)')
})

test('the import offers the only equipment and says what it changes', async ({ page }, testInfo) => {
  const { name, north, used, fresh, year } = await withoutEquipment(page, testInfo, 'import groups')
  await page.goto('/#/history/notebook')
  await page.getByRole('spinbutton', { name: 'Year', exact: true }).fill(String(year))
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill(`05.06\n${name} 62.5x5`)
  const run = page.locator('.notebook-actions button')
  await expect(run).toBeEnabled()
  const row = page.locator('.notebook-equipment')
  await expect(row.locator('.comparison-note')).toBeEmpty()

  await gym(page).first().selectOption({ label: north })
  await expect(row).toContainText(`You used ${used.name} here`)
  await expect(run).toBeEnabled()
  const choice = row.getByRole('combobox', { name: /^Equipment for/ })
  await expect(choice).toHaveValue('')
  await choice.selectOption(fresh.id)
  await expect(row.locator('.comparison-note')).toContainText('Your 5 earlier entries of this exercise (3 without equipment)')
  await choice.selectOption('')
  await expect(row.locator('.comparison-note')).toBeEmpty()
  await expect(run).toBeEnabled()
})

test('the gym and its question stay while the equipment is read again', async ({ page }, testInfo) => {
  const { north } = await twoGyms(page, testInfo, 'reload')
  await page.goto('/#/workouts/new')
  await gym(page).selectOption({ label: north })
  await pick(page, BENCH)
  await expect(question(page, north)).toBeVisible()
  await pick(page, SQUAT)
  let release = () => {}
  const held = new Promise<void>((resolve) => { release = resolve })
  await page.route('**/api/v1/equipment', async (route) => {
    if (route.request().method() === 'GET') await held
    await route.continue()
  })
  await card(page, SQUAT).getByRole('button', { name: 'Add equipment', exact: true }).click()
  await page.getByRole('dialog').getByLabel('Name', { exact: true }).fill(`Synthetic new rack (${runLabel(testInfo)})`)
  await page.getByRole('button', { name: 'Save equipment', exact: true }).click()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(gym(page).locator('option:checked')).toHaveText(north)
  await expect(question(page, north)).toBeVisible()
  release()
  await expect(card(page, SQUAT)).toContainText('This starts a separate comparison group')
})
