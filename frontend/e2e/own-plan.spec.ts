import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page, TestInfo } from '@playwright/test'
import { ownExercise, removeWorkouts, runLabel, runSlot } from './isolation'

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
    await expect(page.getByRole('option', { name: 'Barbell Bench Press', exact: true })).toHaveAttribute('aria-selected', 'true')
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

test('a form that is not saved stays while other plans are switched on and removed', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const create = (name: string, activate = false) => page.request.post(`${API}/plans`, {
    data: { name: `${name} ${mine}`, activate, order: ['A'], modules: [{ label: 'A', items: [{ muscle: 'chest' }] }] },
  })
  try {
    expect((await create('Shown', true)).status()).toBe(201)
    expect((await create('Other')).status()).toBe(201)
    await page.goto('/#/progression/plan')
    const list = page.getByRole('region', { name: 'Saved plans' })
    const row = (name: string) => list.getByRole('listitem').filter({ hasText: `${name} ${mine}` })
    // The plan that is on is on the page without a choice.
    await expect(page.getByRole('heading', { name: `Change Shown ${mine}` })).toBeVisible()
    await page.getByLabel('Name of module A (optional)').fill('Not saved yet')
    // On the narrowest phone the four numbers of a line are side by side and whole.
    const window = page.viewportSize()!
    await page.setViewportSize({ width: 320, height: 640 })
    const reps = page.getByLabel('Reps, A line 1')
    await reps.fill('15-20')
    expect(await reps.evaluate((field: HTMLInputElement) => field.scrollWidth - field.clientWidth)).toBeLessThanOrEqual(0)
    await expectNoHorizontalOverflow(page)
    await page.setViewportSize(window)

    await row('Other').getByRole('button', { name: /^Switch on/ }).click()
    await expect(row('Other').getByRole('button', { name: /^Switch off/ })).toBeVisible()
    await expect(page.getByLabel('Name of module A (optional)')).toHaveValue('Not saved yet')
    page.once('dialog', (dialog) => void dialog.accept())
    await row('Other').getByRole('button', { name: /^Delete/ }).click()
    await expect(row('Other')).toHaveCount(0)
    await expect(page.getByLabel('Name of module A (optional)')).toHaveValue('Not saved yet')
    await expect(page.getByRole('heading', { name: `Change Shown ${mine}` })).toBeVisible()
  } finally {
    await removePlans(page.request, mine)
  }
})

test('a target load is shown as steps', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const exercise = await ownExercise(page.request, testInfo, 'target press')
  const logged = await page.request.post(`${API}/workouts`, { data: {
    title: `Synthetic target ${mine}`, performed_on: '2026-02-02', status: 'completed',
    exercises: [{ exercise_id: exercise.id, loading_convention: 'total', execution: 'bilateral',
      sets: [{ set_type: 'working', status: 'completed', weight_kg: 60, repetitions: 8 }] }],
  } })
  expect(logged.status()).toBe(201)
  try {
    await page.goto('/#/progression/plan')
    await page.getByRole('button', { name: 'New plan' }).or(page.getByRole('heading', { name: 'New plan' })).first().click()
    await page.getByLabel('Name of the plan').fill(`Steps ${mine}`)
    const name = page.getByLabel('Exercise or muscle, A line 1')
    await name.fill(exercise.name)
    await page.getByRole('option', { name: exercise.name }).click()
    await page.getByLabel('Sets, A line 1').fill('3')
    await page.getByLabel('Reps, A line 1').fill('6-10')
    await page.getByLabel('Target kg, A line 1').fill('66')
    // Nothing is shown for a target that is not saved.
    const panel = page.getByRole('region', { name: 'Steps to your targets' })
    await expect(panel).toHaveCount(0)
    await page.getByRole('button', { name: 'Save only' }).click()
    await expect(panel).toContainText('Module A · 66 kg for 6 reps or more in one set')
    const steps = panel.getByRole('list', { name: `Steps for ${exercise.name}` }).getByRole('listitem')
    await expect(steps).toHaveText(['60 kgstart Feb 2, 2026', '62.5 kgnext', '65 kgnot done yet', '67.5 kgnot done yet'])
    await expect(panel).toContainText('Next step: 62.5 kg.')
    // Months without the exercise: the result keeps its date, and the page says that it is not today's level.
    await expect(panel).toContainText('Your next workout is clearly below your best result here: 60 kg × 8 on Feb 2, 2026.')
    await expect(panel).toContainText('66 kg is not one of the available loads. 67.5 kg is the first one that reaches it.')
    await expectNoHorizontalOverflow(page)
    // Without a date there are only the steps.
    await expect(panel).not.toContainText('pace')
    await expect(panel.getByRole('button', { name: /as a goal/ })).toHaveCount(0)

    const year = new Date().getFullYear() + 2
    await page.getByLabel('Target date (optional), A line 1').fill(`${year}-03-31`)
    await expectNoHorizontalOverflow(page)
    await page.getByRole('button', { name: 'Save only' }).click()
    // One session long ago: no comparison, and the page says what is missing.
    await expect(panel).toContainText(`Target date Mar 31, ${year}: too little data to compare your pace.`)
    await expect(panel).toContainText(/At least \d+ more sessions with this exercise needed\./)
    await expect(steps).toHaveCount(4)
    // A goal is made only after a click, and then the target leads to it.
    const goals = async () => (await (await page.request.get(`${API}/goals`)).json() as { id: string; group: { exercise_id: string }; deadline: string }[])
      .filter((goal) => goal.group.exercise_id === exercise.id)
    expect(await goals()).toEqual([])
    await panel.getByRole('button', { name: `Save the target for ${exercise.name} as a goal` }).click()
    await expect(panel).toContainText(`The target for ${exercise.name} is now also one of your goals.`)
    const [goal] = await goals()
    expect(goal.deadline).toBe(`${year}-03-31`)
    await expect(panel.getByRole('link', { name: 'This is also one of your goals' })).toHaveAttribute('href', `#/goals/${goal.id}`)
    await expect(panel.getByRole('button', { name: /as a goal/ })).toHaveCount(0)
    expect((await page.request.delete(`${API}/goals/${goal.id}`)).ok()).toBe(true)

    // Without the target the panel goes, and the date with it.
    await page.getByLabel('Target kg, A line 1').fill('')
    await expect(page.getByLabel('Target date (optional), A line 1')).toHaveCount(0)
    await page.getByRole('button', { name: 'Save only' }).click()
    await expect(panel).toHaveCount(0)
  } finally {
    await removePlans(page.request, mine)
    await removeWorkouts(page.request, (workout) => workout.title === `Synthetic target ${mine}`)
  }
})

test('a hint is previewed, put into the form and hidden', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const library = await (await page.request.get(`${API}/exercises`, { params: { limit: 200 } })).json() as { id: string; canonical_name: string }[]
  const item = (name: string, sets = 3) => ({ exercise_id: library.find((exercise) => exercise.canonical_name === name)!.id, sets, rep_min: 5, rep_max: 8 })
  try {
    // Two days without the calves and the abdominals.
    const response = await page.request.post(`${API}/plans`, { data: {
      name: `Hints ${mine}`, activate: true, order: ['A', 'B'],
      modules: [
        { label: 'A', name: null, items: [item('Barbell Back Squat'), item('Barbell Bench Press'), item('Seated Cable Row')] },
        { label: 'B', name: null, items: [item('Barbell Romanian Deadlift'), item('Seated Dumbbell Shoulder Press'), item('Pull-Up')] },
      ],
    } })
    expect(response.status()).toBe(201)
    await page.goto('/#/progression/plan')
    const hints = page.getByRole('region', { name: 'Hints for this plan' })
    await expect(hints.getByRole('listitem')).toHaveCount(2)
    await expect(hints).toContainText('Calves: no set in a round, also not along the way. About 3 sets would reach the share.')
    await expect(hints).toContainText('They are no recommended volume.')
    await expectNoHorizontalOverflow(page)

    // The preview changes nothing, and closing it neither.
    await hints.getByRole('button', { name: 'See the change for calves' }).click()
    const preview = page.getByRole('dialog', { name: 'Preview of the change' })
    await expect(preview.getByRole('listitem')).toHaveCount(4)
    await expect(preview.getByRole('combobox', { name: 'Change' })).toBeFocused()
    await expect(preview.locator('[data-changed]')).toHaveText(/Any exercise for calves.*3 sets.*new/)
    await expect(preview).toContainText('Calves: now 0 of 3 weighted sets, with the change 3 of 3.5.')
    await preview.getByRole('combobox', { name: 'Change' }).selectOption({ label: 'B: add “Any exercise for calves”, 3 sets' })
    await expect(preview.getByRole('heading', { name: 'Module B with the change' })).toBeVisible()
    await preview.getByRole('button', { name: 'Cancel' }).click()
    await expect(page.getByLabel(/^Exercise or muscle, B line/)).toHaveCount(3)
    // The keyboard goes on at the button that opened it.
    await expect(hints.getByRole('button', { name: 'See the change for calves' })).toBeFocused()

    // Put into the form, it is still not saved. Saving is the same as for any other change.
    await hints.getByRole('button', { name: 'See the change for calves' }).click()
    await preview.getByRole('combobox', { name: 'Change' }).selectOption({ label: 'B: add “Any exercise for calves”, 3 sets' })
    await preview.getByRole('button', { name: 'Put it into the form' }).click()
    await expect(page.getByLabel('Exercise or muscle, B line 4')).toHaveValue('Any exercise for calves')
    await expect(page.getByLabel('Sets, B line 4')).toBeFocused()
    expect((await savedPlan(page.request, `Hints ${mine}`)).revision).toBe(1)
    await page.getByRole('button', { name: 'Save changes' }).click()
    await expect(hints.getByRole('listitem')).toHaveCount(1)
    expect((await savedPlan(page.request, `Hints ${mine}`)).modules[1].items[3]).toMatchObject({ muscle: 'calves', sets: 3 })

    // A hidden hint stays away, also on a page that is opened again.
    await hints.getByRole('button', { name: 'Hide the hint about abdominals' }).press('Enter')
    await expect(hints).toContainText('1 hint hidden. A hidden hint comes back only when you change what it is about')
    await expect(hints.getByRole('heading', { name: 'Hints for this plan' })).toBeFocused()
    await page.reload()
    await expect(hints).toContainText('1 hint hidden. A hidden hint comes back only when you change what it is about')
    await expect(hints.getByRole('listitem')).toHaveCount(0)
    await hints.getByRole('button', { name: 'Show again' }).click()
    await expect(hints.getByRole('listitem')).toHaveCount(1)
  } finally {
    await removePlans(page.request, mine)
  }
})

test('what is typed right after saving stays in the form', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const lines = page.getByLabel(/^Exercise or muscle, A line/)
  try {
    await page.goto('/#/progression/plan')
    await page.getByRole('button', { name: 'Paste text' }).click()
    await page.getByLabel('Text of the plan').fill([`Plan: Quick ${mine}`, 'Order: A', 'A:', 'Barbell Back Squat 3x5-8'].join('\n'))
    await page.locator('.plan-paste').getByRole('button', { name: 'Fill in the form' }).click()
    // The list of plans is slow. The form of the saved plan does not wait for it.
    await page.route(/\/plans$/, async (route) => {
      if (route.request().method() === 'GET') await new Promise((resolve) => setTimeout(resolve, 1500))
      await route.continue()
    })
    for (const count of [2, 3]) {
      const listed = page.waitForResponse((response) => /\/plans$/.test(response.url()) && response.request().method() === 'GET')
      await page.getByRole('button', { name: 'Save only' }).click()
      await page.getByRole('button', { name: 'Add an exercise or a muscle to A' }).click()
      await page.getByLabel(`Exercise or muscle, A line ${count}`).fill(count === 2 ? 'abs' : 'calves')
      await page.getByRole('option', { name: /^Any exercise for/ }).click()
      await listed
      await expect(lines).toHaveCount(count)
      await expect(lines.nth(count - 1)).toHaveValue(count === 2 ? 'Any exercise for abdominals' : 'Any exercise for calves')
    }
  } finally {
    await page.unrouteAll({ behavior: 'ignoreErrors' })
    await removePlans(page.request, mine)
  }
})

test('the hints are there before a plan is saved, and never stop it', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const text = [
    `Plan: Early ${mine}`, 'Order: A, B', 'A:', 'Barbell Back Squat 3x5-8', 'Barbell Bench Press 3x5-8', 'Seated Cable Row 3x8-12',
    'B:', 'Barbell Romanian Deadlift 3x6-10', 'Seated Dumbbell Shoulder Press 3x8-12', 'Pull-Up 3x6-12',
  ]
  const hints = page.getByRole('region', { name: 'Hints for this plan' })
  try {
    await page.goto('/#/progression/plan')
    await page.getByRole('button', { name: 'Paste text' }).click()
    const dialog = page.locator('.plan-paste')
    const field = page.getByLabel('Text of the plan')
    // With a line to correct and with a module that is still empty there is nothing to compare.
    await field.fill([...text.slice(0, 6), 'B:'].join('\n'))
    await expect(dialog.getByRole('status')).toContainText('to correct')
    await expect(hints).toHaveCount(0)
    await field.fill(text.join('\n'))
    await expect(hints.getByRole('listitem')).toHaveCount(2)
    await expect(hints).toContainText('The hints never keep you from saving.')
    await expectNoHorizontalOverflow(page)
    await dialog.getByRole('button', { name: 'Fill in the form' }).click()

    // The same hints are under the form of the plan that nobody saved yet.
    await expect(hints.getByRole('listitem')).toHaveCount(2)
    await hints.getByRole('button', { name: 'See the change for calves' }).click()
    const preview = page.getByRole('dialog', { name: 'Preview of the change' })
    await preview.getByRole('button', { name: 'Put it into the form' }).click()
    await expect(page.getByLabel('Exercise or muscle, A line 4')).toHaveValue('Any exercise for calves')
    await expect(hints.getByRole('listitem')).toHaveCount(1)
    await page.getByRole('button', { name: 'Remove line 4 of A' }).click()
    await expect(hints.getByRole('listitem')).toHaveCount(2)
    await hints.getByRole('button', { name: 'Hide the hint about abdominals' }).click()
    await expect(hints.getByRole('listitem')).toHaveCount(1)
    expect(await savedPlan(page.request, `Early ${mine}`)).toBeUndefined()

    // One hint is still open. The plan is saved as it is, and what was hidden stays away.
    await page.getByRole('button', { name: 'Save only' }).click()
    await expect.poll(async () => (await savedPlan(page.request, `Early ${mine}`))?.modules.map((module) => module.items.length)).toEqual([3, 3])
    await page.reload()
    await expect(hints).toContainText('1 hint hidden. A hidden hint comes back only when you change what it is about')
    await expect(hints.getByRole('listitem')).toHaveCount(1)
    await expect(hints).toContainText('Calves: no set in a round')

    // More sets for the chest are nothing about it, in the form and in the saved plan.
    await page.getByLabel('Sets, A line 2').fill('4')
    await expect(hints).toContainText('1 hint hidden.')
    await page.getByRole('button', { name: 'Save only' }).click()
    await expect.poll(async () => (await savedPlan(page.request, `Early ${mine}`)).revision).toBe(2)
    await expect(hints).toContainText('1 hint hidden.')
    await expect(hints.getByRole('listitem')).toHaveCount(1)
    // A set for the abdominals is, and it brings the hint back already in the form.
    await page.getByRole('button', { name: 'Add an exercise or a muscle to A' }).click()
    await page.getByLabel('Exercise or muscle, A line 4').fill('abs')
    await page.getByRole('option', { name: 'Any exercise for abdominals' }).click()
    await page.getByLabel('Sets, A line 4').fill('1')
    await expect(hints).toContainText(/Abdominals: 1 weighted set/)
    await expect(hints.getByRole('listitem')).toHaveCount(2)
    await page.getByRole('button', { name: 'Remove line 4 of A' }).click()
    await expect(hints).toContainText('1 hint hidden.')
    // Shown again in a changed form, it is shown again in the plan once that is saved.
    await page.getByLabel('Sets, A line 2').fill('5')
    await expect(hints).toContainText('1 hint hidden.')
    await hints.getByRole('button', { name: 'Show again' }).click()
    await expect(hints.getByRole('listitem')).toHaveCount(2)
    await page.getByRole('button', { name: 'Save only' }).click()
    await expect.poll(async () => (await savedPlan(page.request, `Early ${mine}`)).revision).toBe(3)
    await expect(hints).not.toContainText('hidden')
    await expect(hints.getByRole('listitem')).toHaveCount(2)
  } finally {
    await removePlans(page.request, mine)
  }
})

/**
 * A module reads the whole log, and saving one needs a date after every workout. Each execution
 * trains in its own year from 2900, later than every other test, and deletes what it logged.
 */
class PlanLog {
  constructor(
    readonly request: APIRequestContext,
    readonly exercises: Map<string, { id: string; loading_convention: string; execution: string }>,
    readonly year: number,
  ) {}

  static async open(request: APIRequestContext, testInfo: TestInfo) {
    const found = await (await request.get(`${API}/exercises`, { params: { limit: 200 } })).json() as
      { id: string; canonical_name: string; loading_convention: string; execution: string }[]
    return new PlanLog(request, new Map(found.map((item) => [item.canonical_name, item])), 2900 + runSlot(testInfo))
  }

  day(number: number) { return `${this.year}-05-${String(number).padStart(2, '0')}` }

  shown(number: number) {
    const date = new Date(2000, 4, number)
    date.setFullYear(this.year)
    return new Intl.DateTimeFormat('en', { dateStyle: 'medium' }).format(date)
  }

  line(name: string, sets?: number, reps?: [number, number]) {
    return { exercise_id: this.exercises.get(name)!.id, sets, rep_min: reps?.[0], rep_max: reps?.[1] }
  }

  async train(day: number, names: string[]) {
    const response = await this.request.post(`${API}/workouts`, { data: {
      title: 'Synthetic plan workout', performed_on: this.day(day), status: 'completed',
      exercises: names.map((name) => {
        const exercise = this.exercises.get(name)!
        return {
          exercise_id: exercise.id, loading_convention: exercise.loading_convention, execution: exercise.execution,
          sets: Array.from({ length: 3 }, () => ({
            set_type: 'working', status: 'completed', weight_kg: exercise.loading_convention === 'bodyweight' ? null : 40, repetitions: 8,
          })),
        }
      }),
    } })
    expect(response.status()).toBe(201)
    return (await response.json() as { id: string }).id
  }

  /** Three modules; the second workout of each has loads, because all were trained once before. */
  async plan(name: string) {
    await this.train(1, ['Barbell Bench Press', 'Incline Dumbbell Press', 'Seated Cable Row', 'Barbell Back Squat', 'Pull-Up'])
    await this.train(3, ['Barbell Bench Press', 'Incline Dumbbell Press', 'Seated Cable Row', 'Barbell Back Squat', 'Pull-Up'])
    const response = await this.request.post(`${API}/plans`, { data: {
      name, activate: true, order: ['A', 'B', 'C'],
      modules: [
        { label: 'A', name: 'Bench day', items: [this.line('Barbell Bench Press', 4, [5, 8]), this.line('Seated Cable Row', 3, [8, 12])] },
        { label: 'B', name: 'Leg day', items: [this.line('Barbell Back Squat', 4, [5, 8]), { muscle: 'calves' }] },
        { label: 'C', name: null, items: [this.line('Pull-Up', 3, [6, 12]), this.line('Dumbbell Biceps Curl', 2), this.line('Seated Leg Curl', 2)] },
      ],
    } })
    expect(response.status()).toBe(201)
  }

  /** Every workout of this year, also one that a page saved. */
  async clean() {
    const all = await (await this.request.get(`${API}/workouts`)).json() as { id: string; performed_on: string }[]
    for (const { id } of all.filter((item) => item.performed_on.startsWith(`${this.year}-`))) await this.request.delete(`${API}/workouts/${id}`)
  }
}

test('the next module is printed, swapped once and swapped in the plan', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const log = await PlanLog.open(page.request, testInfo)
  try {
    await log.plan(`Swap ${mine}`)
    await page.addInitScript(() => {
      const target = window as unknown as { printed: number }
      target.printed = 0
      window.print = () => { target.printed += 1 }
    })
    const printed = () => page.evaluate(() => (window as unknown as { printed: number }).printed)
    await page.goto('/#/next-workout')
    const workout = page.getByRole('region', { name: 'Proposed exercises' })
    await expect(workout.getByRole('heading', { name: 'A Bench day', level: 2 })).toBeVisible()
    await expect(workout).toContainText(`Swap ${mine}, then B Leg day`)
    // The size and the rejection belong to a workout that AST chooses.
    await expect(page.getByLabel('Sets per exercise')).toHaveCount(0)
    await expect(workout.getByRole('button', { name: 'Reject…' })).toHaveCount(0)
    await expectNoHorizontalOverflow(page)

    // Printing alone saves nothing. The sheet has the substitutes with loads and a place for every set.
    await workout.getByRole('button', { name: 'Print only' }).click()
    expect(await printed()).toBe(1)
    await expect(workout).toContainText('Not saved')
    const sheet = page.locator('.print-sheet')
    await page.emulateMedia({ media: 'print' })
    await expect(sheet.getByRole('heading', { name: /^A Bench day · .* · then B Leg day$/ })).toBeVisible()
    const bench = sheet.getByRole('row', { name: /1\. Barbell Bench Press/ })
    await expect(bench).toContainText(/4 sets × 5–8 reps · \d+(\.\d+)? kg/)
    await expect(bench.locator('.sheet-or')).toHaveCount(2)
    await expect(bench).toContainText(/or Incline Dumbbell Press: 4 sets × 5–8 reps · \d+(\.\d+)? kg per hand/)
    await expect(bench.locator('.set-blanks > span')).toHaveCount(4)
    await page.emulateMedia({ media: 'screen' })

    // Busy takes the next substitute and leaves the plan. Undo goes back.
    const first = workout.getByRole('listitem', { name: /^1\./ })
    await first.getByRole('button', { name: /^Barbell Bench Press is taken, use / }).click()
    await expect(first).toContainText('Instead of Barbell Bench Press, only for this workout.')
    await expect(workout).toContainText('Accepted with changes')
    expect((await savedPlan(page.request, `Swap ${mine}`)).revision).toBe(1)
    await first.getByRole('button', { name: 'Back to Barbell Bench Press' }).click()
    await expect(first.getByRole('heading')).toContainText('Barbell Bench Press')
    await expect(first).not.toContainText('Instead of')

    // The same exercise kept in the plan.
    await first.getByRole('button', { name: 'Use Incline Dumbbell Press instead of Barbell Bench Press' }).click()
    await first.getByRole('button', { name: 'Put Incline Dumbbell Press into the plan instead of Barbell Bench Press' }).click()
    await expect(page.getByText('Incline Dumbbell Press is in your plan now instead of Barbell Bench Press.')).toBeVisible()
    await expect(first).not.toContainText('Instead of')
    const plan = await savedPlan(page.request, `Swap ${mine}`)
    expect(plan.revision).toBe(2)
    expect(plan.modules[0].items[0]).toMatchObject({ exercise_name: 'Incline Dumbbell Press', sets: 4, rep_min: 5, rep_max: 8 })
    // Another module can be looked at while this one waits, and the saved one is still there.
    await page.getByRole('combobox', { name: 'Module' }).selectOption('C')
    await expect(workout.getByRole('heading', { name: 'C', level: 2, exact: true })).toBeVisible()
    await expect(workout).toContainText('Your saved workout waits.')
    await page.getByRole('combobox', { name: 'Module' }).selectOption('A')
    await expect(workout).toContainText('Accepted with changes')
    await expectNoHorizontalOverflow(page)
  } finally {
    await removePlans(page.request, mine)
    await log.clean()
  }
})

test('the page says what counted, what was skipped, and asks for what it cannot know', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const log = await PlanLog.open(page.request, testInfo)
  try {
    await log.plan(`Place ${mine}`)
    await log.train(5, ['Barbell Bench Press', 'Seated Cable Row'])
    await log.train(7, ['Pull-Up', 'Dumbbell Biceps Curl'])
    await page.goto('/#/next-workout')
    const workout = page.getByRole('region', { name: 'Proposed exercises' })
    // C instead of B: the order goes on with A, and says that B was skipped.
    await expect(workout.getByRole('heading', { name: 'A Bench day', level: 2 })).toBeVisible()
    await expect(workout).toContainText(`Last: C on ${log.shown(7)}`)
    await expect(workout).toContainText('B Leg day was skipped.')

    // A correction moves the place at once.
    await workout.getByRole('button', { name: `Change what the workout on ${log.shown(7)} counted as` }).click()
    await workout.getByRole('combobox', { name: `What was the workout on ${log.shown(7)}?` }).selectOption({ label: 'Outside the plan' })
    await expect(workout.getByRole('heading', { name: 'B Leg day', level: 2 })).toBeVisible()
    await expect(workout).toContainText(`Last: A Bench day on ${log.shown(5)}`)

    // Without the plan for once, and back.
    await page.getByRole('button', { name: 'Without the plan this time' }).click()
    await expect(workout).toContainText(`Chosen by AST. Place ${mine} is on and waits.`)
    await expect(page.getByLabel('Sets per exercise')).toBeVisible()
    await expect(workout.getByRole('button', { name: 'Reject…' })).toBeVisible()
    await workout.getByRole('button', { name: 'Back to the plan' }).click()
    await expect(workout.getByRole('heading', { name: 'B Leg day', level: 2 })).toBeVisible()
    await expectNoHorizontalOverflow(page)

    // The dashboard names the module too.
    await page.goto('/#/')
    await expect(page.locator('.next-summary')).toContainText(`B Leg day · Place ${mine}`)
  } finally {
    await removePlans(page.request, mine)
    await log.clean()
  }
})

test('an imported and a finished workout say what they counted as, and a correction stays', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const log = await PlanLog.open(page.request, testInfo)
  const result = page.getByRole('region', { name: 'After this workout', exact: true })
  const next = result.locator('.next-summary')
  let imported = ''
  try {
    await log.plan(`Result ${mine}`)

    // The notes take no later day than today, and here the plan was saved after a workout of a later year.
    const now = new Date()
    await page.goto('/#/history/notebook')
    await page.getByRole('spinbutton', { name: 'Year', exact: true }).fill(String(now.getFullYear()))
    await page.getByRole('textbox', { name: 'Notebook text', exact: true })
      .fill(`${String(now.getDate()).padStart(2, '0')}.${String(now.getMonth() + 1).padStart(2, '0')}\nBarbell Bench Press 60x8\nSeated Cable Row 50x10`)
    await expect(page.getByText('Ready to import.', { exact: true })).toBeVisible()
    await page.getByRole('button', { name: 'Import 1 workout', exact: true }).click()
    await expect(result).toContainText(`It does not count in Result ${mine}: it is from before the plan`)
    imported = page.url().split('/').at(-1)!

    // The address of an import of two workouts: a whole module, and nothing of any.
    const change = result.getByRole('button', { name: `Change what the workout on ${log.shown(7)} counted as` })
    const choice = result.getByRole('combobox', { name: `What was the workout on ${log.shown(7)}?` })
    const two = [await log.train(5, ['Barbell Bench Press', 'Seated Cable Row']), await log.train(7, ['Dumbbell Lateral Raise'])]
    await page.goto(`/#/history/saved/${two.join()}`)
    await expect(result).toContainText('Counted as module A Bench day')
    await expect(result).toContainText('Counted as outside the plan')
    await expect(next).toContainText('B Leg day')

    // A correction moves the next workout at once, and the focus stays where it was.
    await change.click()
    await expect(choice).toBeFocused()
    await choice.selectOption({ label: 'B Leg day' })
    await expect(result).toContainText('Counted as module B Leg day')
    await expect(change).toBeFocused()
    await expect(next).toContainText(`C · Result ${mine}`)
    await page.reload()
    await expect(result).toContainText('Counted as module B Leg day')
    await expectNoHorizontalOverflow(page)

    // Finished in the form, and seen on the screen of a workout logged set by set.
    const draft = await page.request.post(`${API}/workouts`, { data: {
      title: 'Synthetic draft', performed_on: log.day(9), status: 'draft',
      exercises: [{ exercise_id: log.line('Dumbbell Biceps Curl').exercise_id, loading_convention: 'per_hand', execution: 'bilateral',
        sets: [{ set_type: 'working', status: 'completed', weight_kg: 12, repetitions: 8 }] }],
    } })
    expect(draft.status()).toBe(201)
    const { id } = await draft.json() as { id: string }
    await page.goto(`/#/workouts/${id}`)
    await page.getByRole('button', { name: 'Finish workout' }).click()
    // One line of three is less than half, and only the owner knows that it was the module.
    await expect(result).toContainText('had 1 of 3 from C, less than half, so it did not count. Missing: Pull-Up, Seated Leg Curl.')
    await result.getByRole('button', { name: 'Count it as done' }).click()
    await expect(result).toContainText('Counted as module C')
    await expect(next).toContainText('A Bench day')
    await page.goto(`/#/train/${id}`)
    await expect(page.getByRole('region', { name: 'Workout finished' })).toContainText('Counted as module C')

    // Taken back, the rules decide again.
    await page.goto(`/#/history/saved/${two[1]}`)
    await change.click()
    await choice.selectOption({ label: 'As AST counts it' })
    await expect(result).toContainText('Counted as outside the plan')

    // With no plan on, the page says nothing about plans.
    await removePlans(page.request, mine)
    await page.goto(`/#/history/saved/${id}`)
    await expect(result.getByRole('heading', { name: 'New records' })).toBeVisible()
    await expect(next.locator('ol, p').first()).toBeVisible()
    await expect(result).not.toContainText('Count')
  } finally {
    await removePlans(page.request, mine)
    await log.clean()
    if (imported) await page.request.delete(`${API}/workouts/${imported}`)
  }
})

test('a template fills in the form, saves nothing and asks before it replaces entries', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const name = page.getByLabel('Name of the plan')
  const fillIn = (template: string) => page.getByRole('button', { name: `Fill in the form: ${template}` })
  const choose = () => page.getByRole('button', { name: 'Start from a template' }).click()
  const count = async () => (await (await page.request.get(`${API}/plans`)).json() as { name: string }[]).filter((plan) => plan.name.includes(mine)).length
  let answer = false
  const asked: string[] = []
  page.on('dialog', (dialog) => { asked.push(dialog.message()); void (answer ? dialog.accept() : dialog.dismiss()) })
  try {
    await page.goto('/#/progression/plan')
    // A saved plan of another test can be on the page, so this one begins with a new plan of its own.
    await page.getByRole('heading', { name: /^(New plan|Change )/, level: 2 }).waitFor()
    await choose()
    await expect(page.getByRole('heading', { name: 'Templates' })).toBeFocused()
    // Before the choice: whom it is for, the modules and the sets.
    const card = page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: 'Full body, 2 workouts' }) })
    await expect(card).toContainText('For two workouts a week')
    await expect(card).toContainText('2 modules, 35 sets in one round')
    await expect(card.getByRole('heading', { name: 'A Quadriceps and chest · 18 sets' })).toBeVisible()
    await expect(page.locator('.plan-template-list > li')).toHaveCount(5)
    await expectNoHorizontalOverflow(page)
    await fillIn('Full body, 2 workouts').click()
    await expect(name).toBeFocused()
    await expect(name).toHaveValue('Full body, 2 workouts')
    await expect(places(page)).toHaveCount(2)
    await expect(page.getByLabel('Exercise or muscle, A line 1')).toHaveValue('Any exercise for quadriceps')
    expect(asked).toEqual([])

    // The form now holds entries that are not saved: another template asks, and "no" keeps them.
    await name.fill(`Template ${mine}`)
    await choose()
    await fillIn('Push, pull, legs, 3 workouts').click()
    expect(asked).toEqual(['The form has entries that are not saved. Replace them with the template?'])
    await page.getByRole('button', { name: 'Cancel' }).click()
    await expect(name).toHaveValue(`Template ${mine}`)
    expect(await count()).toBe(0)
    await page.getByRole('button', { name: 'Save only' }).click()
    await expect(page.getByRole('heading', { name: `Change Template ${mine}` })).toBeVisible()

    // From a saved plan a template makes a new one, and the saved plan stays.
    const before = await savedPlan(page.request, `Template ${mine}`)
    await choose()
    await expect(page.getByText(`The template becomes a new plan. Template ${mine} stays as it is.`)).toBeVisible()
    await fillIn('Push, pull, legs, 3 workouts').click()
    await expect(page.getByRole('heading', { name: 'New plan', level: 2 })).toBeVisible()
    await expect(page.getByLabel('Exercise or muscle, B line 3')).toHaveValue('Cable Face Pull')
    expect(await savedPlan(page.request, `Template ${mine}`)).toEqual(before)
    expect(asked).toHaveLength(1)

    answer = true
    await choose()
    await fillIn('Short workouts, 30 to 40 minutes').click()
    await expect(name).toHaveValue('Short workouts, 30 to 40 minutes')
    expect(asked).toHaveLength(2)

    // The hints work on the filled form at once: with one line taken out they name its muscle.
    await page.getByRole('button', { name: 'Remove line 1 of B' }).click()
    await expect(page.locator('.own-hints')).toContainText(/hamstrings/i)
    await name.fill(`Second ${mine}`)
    await page.getByRole('button', { name: 'Save only' }).click()
    await expect(page.getByRole('heading', { name: `Change Second ${mine}` })).toBeVisible()
    expect(await count()).toBe(2)
  } finally {
    await removePlans(page.request, mine)
  }
})

test('a plan is shown over 8 weeks before and after it is saved, and nothing is written', async ({ page }, testInfo) => {
  const mine = label(testInfo)
  const own = await ownExercise(page.request, testInfo, 'press')
  const other = await ownExercise(page.request, testInfo, 'pull')
  const text = `Plan: Ahead ${mine}\nOrder: A, B\n\nA: Press day\n${own.name} 3x5-8 target 45 start 40\n\nB:\n${other.name} 3x8-12`
  const panel = page.locator('.plan-preview')
  const changes: string[] = []
  page.on('request', (request) => {
    if (request.method() !== 'GET' && !/\/plans\/(preview|hints|parse)$/.test(request.url())) changes.push(`${request.method()} ${request.url()}`)
  })
  try {
    await page.goto('/#/progression/plan')
    await page.getByRole('heading', { name: /^(New plan|Change )/, level: 2 }).waitFor()

    // A template, without the form being filled in. It begins with its own number of workouts.
    await page.getByRole('button', { name: 'Start from a template' }).click()
    const ofTemplate = page.getByRole('button', { name: 'Preview 8 weeks: Full body, 2 workouts' })
    await ofTemplate.click()
    await expect(page.getByRole('heading', { name: '8 weeks of Full body, 2 workouts' })).toBeFocused()
    await expect(panel.getByLabel('Workouts a week')).toHaveValue('2')
    await expect(panel.getByRole('table')).toHaveCount(2)
    await expect(panel.locator('.preview-sentence')).toHaveText('This is what the rules of AST give on the assumption that you train exactly like this: 2 workouts a week, every set as aimed.')
    await expectNoHorizontalOverflow(page)
    await panel.getByRole('button', { name: 'Close preview' }).click()
    await expect(panel).toHaveCount(0)
    await expect(ofTemplate).toBeFocused()
    await page.getByRole('button', { name: 'Cancel' }).click()

    // What is in the form, which stays as it was typed.
    await page.getByRole('button', { name: 'Paste text' }).click()
    await page.getByLabel('Text of the plan').fill(text)
    await page.getByRole('button', { name: 'Fill in the form' }).click()
    const ofForm = page.getByRole('button', { name: 'Preview 8 weeks', exact: true })
    await ofForm.click()
    const press = panel.getByRole('row', { name: new RegExp(own.name) })
    await expect(panel.getByRole('region', { name: 'Module A Press day, week by week' })).toBeVisible()
    await expect(press.getByRole('cell').first()).toContainText('40 × 5')
    await expect(panel.getByLabel('Workouts a week')).toHaveValue('3')
    const missing = panel.getByRole('region', { name: 'What is missing' })
    await expect(missing).toContainText(`${other.name} (B)`)
    await expect(missing).not.toContainText(own.name)
    await expect(panel.getByRole('region', { name: 'Target loads' })).toContainText(/Module A, .*: 45 kg for 5 reps or more in one set – would be done after workout \d+, in week \d/)
    await expect(panel.getByRole('region', { name: 'When the load changes' })).toContainText(/42\.5 kg in week \d \(workout \d+\)/)
    await panel.getByLabel('Assume').selectOption({ label: 'Every set as aimed, week 5 off' })
    await expect(panel.getByRole('columnheader', { name: 'Week 5 off' })).toHaveCount(2)
    await expect(press.getByRole('cell').nth(4)).toBeEmpty()
    await panel.getByLabel('Assume').selectOption({ label: 'Every third time, reps missing in the last set' })
    await expect(press).toContainText('last set −2')
    await expectNoHorizontalOverflow(page)
    await panel.getByRole('button', { name: 'Close preview' }).click()
    await expect(ofForm).toBeFocused()
    await expect(page.getByLabel('Name of the plan')).toHaveValue(`Ahead ${mine}`)
    await expect(page.getByLabel('Start kg, A line 1')).toHaveValue('40')
    expect(changes).toEqual([])

    // A form that cannot be saved has no preview either, and says why.
    await page.getByLabel('Reps, A line 1').fill('8-5')
    await ofForm.click()
    await expect(page.getByRole('alert')).toContainText('is no range of repetitions')
    await expect(page.getByLabel('Reps, A line 1')).toBeFocused()
    await page.getByLabel('Reps, A line 1').fill('5-8')

    await page.getByRole('button', { name: 'Save only' }).click()
    await expect(page.getByRole('heading', { name: `Change Ahead ${mine}` })).toBeVisible()
    await page.getByRole('button', { name: `Preview 8 weeks: Ahead ${mine}` }).click()
    await expect(press.getByRole('cell').first()).toContainText('40 × 5')

    // On paper only the preview, with every week.
    await page.emulateMedia({ media: 'print' })
    await expect(panel.getByRole('heading', { name: `8 weeks of Ahead ${mine}` })).toBeVisible()
    await expect(panel.getByRole('columnheader', { name: 'Week 8' }).first()).toBeVisible()
    for (const hidden of [page.locator('.own-plans'), panel.getByLabel('Workouts a week'), panel.getByRole('button', { name: 'Print' })]) {
      await expect(hidden).toBeHidden()
    }
    await page.emulateMedia({ media: 'screen' })
    // Another choice in the list closes it.
    await page.getByRole('button', { name: `Open Ahead ${mine}` }).click()
    await expect(panel).toHaveCount(0)
  } finally {
    await removePlans(page.request, mine)
  }
})
