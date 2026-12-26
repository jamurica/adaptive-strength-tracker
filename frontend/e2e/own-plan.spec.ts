import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page, TestInfo } from '@playwright/test'
import { runLabel } from './isolation'

const API = '/api/v1'

/** A plan that is on changes the next workout of every later test, so each test removes its own. */
async function removePlans(request: APIRequestContext, label: string) {
  const plans = await (await request.get(`${API}/plans`)).json() as { id: string; name: string }[]
  for (const plan of plans.filter((item) => item.name.includes(label))) await request.delete(`${API}/plans/${plan.id}`)
}

async function savedPlan(request: APIRequestContext, name: string) {
  const plans = await (await request.get(`${API}/plans`)).json() as {
    name: string; active: boolean; order: string[]; revision: number
    modules: { label: string; name: string | null; items: { exercise_name: string | null; muscle: string | null; sets: number; rep_min: number; rep_max: number; start_load_kg: number | null }[] }[]
  }[]
  return plans.find((plan) => plan.name === name)!
}

async function expectNoHorizontalOverflow(page: Page) {
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(page.viewportSize()!.width)
}

/** The places of the order in the form. */
const places = (page: Page) => page.getByRole('group', { name: 'Order' }).getByRole('button', { name: /out of the order$/ })

const label = (testInfo: TestInfo) => `(${runLabel(testInfo)})`

test('a plan is written with the keyboard, saved and switched on', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  try {
    await page.goto('/#/next-workout')
    await page.getByRole('navigation', { name: 'Next workout views' }).getByRole('link', { name: 'My plan' }).click()
    await expect(page.getByRole('heading', { name: 'My plan', level: 1 })).toBeVisible()
    const enter = async (...texts: string[]) => {
      for (const text of texts) {
        if (text) await page.keyboard.type(text)
        await page.keyboard.press('Enter')
      }
    }
    await page.getByLabel('Name of the plan').focus()
    await enter(`Keys ${mine}`, 'Bench day')
    await expect(page.getByLabel('Exercise or muscle, A line 1')).toBeFocused()
    await page.keyboard.type('barbell bench')
    await expect(page.getByRole('option', { name: 'Barbell Bench Press' })).toHaveAttribute('aria-selected', 'true')
    // The first suggestion, 4 sets of 5 to 8, then a line for a muscle in Polish with one number.
    await enter('', '4', '5-8', 'barki', '3', '10')
    await expect(page.getByLabel('Reps, A line 2')).toHaveValue('8-10')
    await expect(page.getByLabel('Exercise or muscle, A line 2')).toHaveValue('Any exercise for shoulders')
    await expect(page.getByLabel('Target kg, A line 2')).toBeDisabled()
    // Enter on an empty line leaves the module, and the line goes.
    await enter('')
    await expect(page.getByRole('button', { name: 'Add a module' })).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.getByLabel('Name of module B (optional)')).toBeFocused()
    await enter('Leg day', 'back squat', '4', '5-8')
    await expect(places(page)).toHaveCount(2)

    // What is not a name of the library is not saved in silence.
    await page.keyboard.type('zzz qqq')
    await page.keyboard.press('Tab')
    await page.getByRole('button', { name: 'Save and switch on' }).click()
    await expect(page.getByRole('alert')).toHaveText('Module B: choose an exercise or a muscle for “zzz qqq”.')
    await expect(page.getByLabel('Exercise or muscle, B line 2')).toBeFocused()
    await page.getByRole('button', { name: 'Remove line 2 of B' }).click()
    await expectNoHorizontalOverflow(page)
    await page.getByRole('button', { name: 'Save and switch on' }).click()
    await expect(page).toHaveURL(/#\/next-workout$/)

    const plan = await savedPlan(page.request, `Keys ${mine}`)
    expect(plan).toMatchObject({ active: true, order: ['A', 'B'], revision: 1 })
    expect(plan.modules.map((module) => [module.name, module.items.length])).toEqual([['Bench day', 2], ['Leg day', 1]])
    expect(plan.modules[0].items[1]).toMatchObject({ muscle: 'shoulders', sets: 3, rep_min: 8, rep_max: 10 })
  } finally {
    await removePlans(page.request, mine)
  }
})

test('a pasted plan is checked line by line and fills in the form', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const text = [
    `Plan: Text ${mine}`, 'Order: A, B', '', 'A: Bench day', 'Barbell Bench Press 4x5-8 target 100', 'Dumbbell Bench 3x10', 'plecy 80x8', '',
    'B:', 'Barbell Back Squat 4x5-8', 'Seated Dumbbell Shoulder Press 3x8-12 start 14',
  ]
  try {
    await page.goto('/#/progression/plan')
    await page.getByRole('button', { name: 'Paste text' }).click()
    const field = page.getByLabel('Text of the plan')
    await expect(field).toBeFocused()
    await field.fill(text.join('\n'))
    const read = page.locator('.plan-read')
    await expect(read).toContainText('Line 7: “80x8” – In a plan the first number is sets, not the load.')
    const use = page.getByRole('button', { name: 'Fill in the form' })
    await expect(use).toBeDisabled()
    await field.fill(text.join('\n').replace('80x8', '3x8'))
    await expect(read).toContainText('Any exercise for back3 × 6–8')
    await expect(read).toContainText('Seated Dumbbell Shoulder Press3 × 8–12 · start 14 kg per hand')
    await read.getByLabel('Which exercise is “Dumbbell Bench”?').selectOption({ label: 'Flat Dumbbell Bench Press' })
    await expect(page.locator('.plan-paste').getByRole('status')).toContainText('Everything was read.')
    await expectNoHorizontalOverflow(page)
    // Nothing is saved until the form is.
    expect(await savedPlan(page.request, `Text ${mine}`)).toBeUndefined()
    await use.click()
    await expect(page.getByLabel('Exercise or muscle, A line 2')).toHaveValue('Flat Dumbbell Bench Press')
    await expect(page.getByLabel('Reps, A line 2')).toHaveValue('8-10')
    await page.getByRole('button', { name: 'Save only' }).click()
    await expect(page.getByRole('heading', { name: `Change Text ${mine}` })).toBeVisible()
    const plan = await savedPlan(page.request, `Text ${mine}`)
    expect(plan.active).toBe(false)
    expect(plan.modules[1].items[1]).toMatchObject({ start_load_kg: 14, rep_min: 8, rep_max: 12 })
  } finally {
    await removePlans(page.request, mine)
  }
})

test('one of several plans is on, and its order changes with a few clicks', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const exercises = await (await page.request.get(`${API}/exercises`, { params: { limit: 200 } })).json() as { id: string; canonical_name: string }[]
  const lines = ['Barbell Bench Press', 'Barbell Back Squat', 'Pull-Up'].map((name) => [{ exercise_id: exercises.find((item) => item.canonical_name === name)!.id }])
  const create = (name: string) => page.request.post(`${API}/plans`, {
    data: { name: `${name} ${mine}`, order: ['A', 'B', 'C'], modules: lines.map((items, index) => ({ label: 'ABC'[index], items })) },
  })
  try {
    expect((await create('First')).status()).toBe(201)
    expect((await create('Second')).status()).toBe(201)
    await page.goto('/#/progression/plan')
    const list = page.getByRole('region', { name: 'Saved plans' })
    const row = (name: string) => list.getByRole('listitem').filter({ hasText: `${name} ${mine}` })
    await row('First').getByRole('button', { name: /^Switch on/ }).click()
    await expect(row('First')).toContainText('On')
    await row('Second').getByRole('button', { name: /^Switch on/ }).click()
    await expect(row('Second').getByRole('button', { name: /^Switch off/ })).toBeVisible()
    await expect(row('First').getByRole('button', { name: /^Switch on/ })).toBeVisible()

    // A, B, C becomes A, B, A, B: C goes out of the order, and that is all.
    await row('Second').getByRole('button', { name: `Open Second ${mine}` }).click()
    await expect(page.getByRole('heading', { name: `Change Second ${mine}` })).toBeVisible()
    await page.getByRole('button', { name: 'Take C at place 3 out of the order' }).click()
    await expect(page.getByText('Not in the order, so it will not come next: C.')).toBeVisible()
    await page.getByRole('button', { name: 'Add A to the order' }).click()
    await page.getByRole('button', { name: 'Add B to the order' }).click()
    await expect(page.getByText('This is the same as A, B, which starts again at its end.')).toBeVisible()
    await expect(page.getByRole('combobox', { name: 'Next workout', exact: true })).toHaveValue('0')

    // Unsaved entries are asked about before another plan takes their place.
    page.once('dialog', (dialog) => void dialog.dismiss())
    await list.getByRole('button', { name: `Open First ${mine}` }).click()
    await expect(places(page)).toHaveCount(4)
    await page.getByRole('button', { name: 'Save changes' }).click()
    await expect(row('Second')).toContainText('A, B · version 2')
    expect(await savedPlan(page.request, `Second ${mine}`)).toMatchObject({ order: ['A', 'B'], revision: 2, active: true })

    page.once('dialog', (dialog) => void dialog.accept())
    await row('First').getByRole('button', { name: /^Delete/ }).click()
    await expect(row('First')).toHaveCount(0)
    await expectNoHorizontalOverflow(page)
  } finally {
    await removePlans(page.request, mine)
  }
})
