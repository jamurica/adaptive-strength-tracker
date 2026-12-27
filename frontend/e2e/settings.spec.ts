import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { ownExercise, removeWorkouts } from './isolation'

/** Compared with the size of the screen: on a phone `window.innerWidth` grows with a page that is too wide. */
async function expectNoHorizontalOverflow(page: Page) {
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(page.viewportSize()!.width)
}

/** Settings belong to the owner, so to every test of the run: each test puts the defaults back. */
test.afterEach(async ({ request }) => {
  expect((await request.put('/api/v1/settings', { data: {} })).status()).toBe(200)
  expect((await request.put('/api/v1/settings/profile', { data: { profile: null } })).status()).toBe(200)
})

test('own values are saved, used by the other pages and can be cleared', async ({ page }) => {
  await page.goto('/#/')
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Settings' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Settings' })).toBeVisible()
  const save = page.getByRole('button', { name: 'Save settings' })
  const from = page.getByLabel('Moderate from (sets per week)')
  const above = page.getByLabel('High above (sets per week)')
  const exercises = page.getByRole('combobox', { name: 'Exercises', exact: true })
  const sets = page.getByRole('combobox', { name: 'Sets per exercise' })
  await expect(from).toHaveValue('')
  await expect(page.getByText('Default: 10', { exact: true })).toBeVisible()
  await expect(page.getByText('Default: 30', { exact: true })).toBeVisible()
  await expect(save).toBeDisabled()

  await from.fill('4')
  await save.click()
  await expect(page.getByRole('alert')).toHaveText('Give both limits of the muscle map, or leave both empty.')
  await above.fill('6.5')
  await expect(page.getByRole('alert')).toHaveCount(0)
  await page.getByLabel('Oldest measurement used (days before the workout)').fill('14')
  await exercises.selectOption('4')
  await sets.selectOption('2')
  const lighterLoad = page.getByLabel('Load (% of the ordinary one)')
  await expect(page.locator('#source-lighter_load_percent')).toHaveText('Default: 90')
  await lighterLoad.fill('85')
  await save.click()
  await expect(page.getByText('Settings saved.')).toBeVisible()
  await expect(save).toBeDisabled()
  await expectNoHorizontalOverflow(page)

  await page.reload()
  await expect(from).toHaveValue('4')
  await expect(sets).toHaveValue('2')
  await expect(lighterLoad).toHaveValue('85')

  await page.goto('/#/analytics/map')
  await expect(page.locator('.map-legend')).toContainText('6.5')
  await page.getByRole('link', { name: 'Change the limits in Settings' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Settings' })).toBeVisible()

  // Another number for this workout goes before the default, and the first option leads back to it. Both
  // are chosen here, because a proposal that another test left waiting keeps the size it was saved with.
  await page.goto('/#/next-workout')
  await page.locator('.lighter-week summary').click()
  await expect(page.getByText('It keeps about 85% of the load and 60% of the sets.')).toBeVisible()
  for (const [control, own] of [[exercises, 'Your default (4)'], [sets, 'Your default (2)']] as const) {
    await control.selectOption('3')
    await expect(control).toHaveValue('3')
    await expect(control.locator('option').first()).toHaveText('Usual')
    await control.selectOption('')
    await expect(control.locator('option').first()).toHaveText(own)
  }
  await expect(page.getByRole('region', { name: 'Proposed exercises' }).getByText('2 sets', { exact: false }).first()).toBeVisible()

  await page.goto('/#/settings')
  await from.fill('')
  await above.fill('')
  await exercises.selectOption('')
  await lighterLoad.fill('')
  await save.click()
  await expect(save).toBeDisabled()
  const stored = await (await page.request.get('/api/v1/settings')).json() as { own: Record<string, number | null> }
  expect(stored.own).toEqual({
    muscle_map_moderate_from: null, muscle_map_high_above: null, body_mass_max_age_days: 14,
    default_exercises: null, default_sets: 2, lighter_load_percent: null, lighter_sets_percent: null,
  })
})

test('a training profile shows what it changes before it is used, and own values go first', async ({ page, request }) => {
  await page.goto('/#/settings')
  const profiles = page.getByRole('region', { name: 'Training profile' })
  const profile = (name: string) => profiles.getByRole('radio', { name: new RegExp(`^${name}`) })
  const changes = profiles.getByRole('region', { name: 'What changes with Strength' })
  const row = (name: string) => changes.getByRole('row').filter({ hasText: name })
  const chosen = async () => (await (await request.get('/api/v1/settings')).json() as { profile: unknown }).profile
  await expect(profiles.getByText('In use: Hybrid (the default).')).toBeVisible()
  await expect(profiles.getByRole('radio')).toHaveCount(4)
  await expect(profile('Hybrid')).toBeChecked()
  await expect(changes).toHaveCount(0)

  // Looking at another profile stores nothing.
  await profile('Strength').check()
  await expect(changes.getByText('Nothing is saved yet.')).toBeVisible()
  await expect(row('Sets per exercise').getByRole('cell')).toHaveText(['Usual (from your last workouts)', '4 (profile)'])
  await expect(row('Map: moderate from').getByRole('cell')).toHaveText(['10 (default)', '5 (profile)'])
  await expect(changes.getByText('Your workouts, records, measurements and goals do not change.')).toBeVisible()
  await profiles.getByText('All values of Strength').click()
  await expect(profiles.getByText('Barbell Back Squat, Barbell Bench Press, Barbell Deadlift')).toBeVisible()
  await expect(profiles.locator('.profile-values').getByText('rises by at most 5% or one step at a time')).toBeVisible()
  await expectNoHorizontalOverflow(page)
  expect(await chosen()).toEqual({ name: 'hybrid', source: 'default' })
  await changes.getByRole('button', { name: 'Keep Hybrid' }).click()
  await expect(changes).toHaveCount(0)
  await expect(profile('Hybrid')).toBeFocused()
  await profile('Maintenance').check()
  await expect(profiles.getByText('Older adults kept less of their muscle size')).toBeVisible()

  // A typed value that is not saved stays while the profile changes, and an own value goes first.
  const from = page.getByLabel('Moderate from (sets per week)')
  const above = page.getByLabel('High above (sets per week)')
  await from.fill('6')
  await profile('Strength').check()
  await changes.getByRole('button', { name: 'Use Strength' }).click()
  await expect(page.getByText('Strength is your training profile now.')).toBeVisible()
  await expect(profiles.getByText('In use: Strength (your choice).')).toBeVisible()
  await expect(profile('Strength')).toBeFocused()
  await expect(from).toHaveValue('6')
  await expect(page.getByText('Your value, in place of “Profile Strength: 5”')).toBeVisible()
  await expect(page.getByText('Profile Strength: 10', { exact: true })).toBeVisible()
  await expect(page.getByRole('combobox', { name: 'Sets per exercise' }).locator('option').first()).toHaveText('Profile Strength: 4')
  await above.fill('8')
  await page.getByRole('button', { name: 'Save settings' }).click()
  await expect(page.getByText('Settings saved.')).toBeVisible()
  await profile('Hypertrophy').check()
  const next = profiles.getByRole('region', { name: 'What changes with Hypertrophy' })
  await expect(next.getByRole('row').filter({ hasText: 'Map: high above' }).getByRole('cell'))
    .toHaveText(['8 (your value)', '8 (your value)'])

  await page.reload()
  await expect(profile('Strength')).toBeChecked()
  await expect(from).toHaveValue('6')
  expect(await chosen()).toEqual({ name: 'strength', source: 'own' })
  await page.goto('/#/analytics/map')
  await expect(page.locator('.map-legend')).toContainText('8')
})

test('the ranges in use name where they come from', async ({ page, request }) => {
  type Entry = { id: string; canonical_name: string }
  const found = await (await request.get('/api/v1/exercises', { params: { limit: 200 } })).json() as Entry[]
  const id = (name: string) => found.find((item) => item.canonical_name === name)!.id
  const [squat, curl, bench] = [id('Barbell Back Squat'), id('EZ-Bar Curl'), id('Barbell Bench Press')]
  const today = await page.evaluate(() => new Date().toLocaleDateString('sv'))
  const entry = (exercise: string) => ({
    exercise_id: exercise, loading_convention: 'total', execution: 'bilateral',
    sets: [{ set_type: 'working', status: 'completed', weight_kg: 40, repetitions: 5 }],
  })
  const title = 'Synthetic ranges in use'
  const logged = await request.post('/api/v1/workouts', {
    data: { title, performed_on: today, status: 'completed', exercises: [squat, curl, bench].map(entry) },
  })
  expect(logged.status(), await logged.text()).toBe(201)
  try {
    expect((await request.put(`/api/v1/progression/rep-ranges/${bench}`, { data: { rep_min: 4, rep_max: 7 } })).status()).toBe(200)
    expect((await request.put('/api/v1/settings/profile', { data: { profile: 'strength' } })).status()).toBe(200)
    await page.goto('/#/settings')
    await page.getByText('Ranges of the exercises you trained in the last year').click()
    const table = page.getByRole('region', { name: 'Ranges of the exercises you trained in the last year' }).getByRole('table')
    const cells = (name: string) => table.getByRole('row').filter({ hasText: name }).getByRole('cell')
    await expect(cells('Barbell Back Squat')).toHaveText(['3–6', 'Profile Strength'])
    await expect(cells('EZ-Bar Curl')).toHaveText(['8–10', 'Profile Strength'])
    await expect(cells('Barbell Bench Press')).toHaveText(['4–7', 'Your range'])
    await page.getByRole('button', { name: 'Remove the range for Barbell Bench Press' }).click()
    // The list is read again and is closed then.
    await expect(table).toBeHidden()
    await page.getByText('Ranges of the exercises you trained in the last year').click()
    await expect(cells('Barbell Bench Press')).toHaveText(['3–6', 'Profile Strength'])
  } finally {
    await request.delete(`/api/v1/progression/rep-ranges/${bench}`)
    await removeWorkouts(request, (workout) => workout.title === title)
  }
})

test('leaving with changes that are not saved asks first', async ({ page }) => {
  await page.goto('/#/settings')
  const sets = page.getByRole('combobox', { name: 'Sets per exercise' })
  await sets.selectOption('5')
  page.once('dialog', (dialog) => dialog.dismiss())
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Equipment' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Settings' })).toBeVisible()
  await expect(sets).toHaveValue('5')
})

test('repetition ranges are added, changed and removed on one page', async ({ page, request }, testInfo) => {
  const { name } = await ownExercise(request, testInfo, 'range')
  await page.goto('/#/settings')
  await page.getByRole('button', { name: 'Add a range' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByLabel('Search exercises')).toBeFocused()
  await dialog.getByLabel('Search exercises').fill(name)
  await dialog.getByRole('button', { name, exact: true }).click()
  await expect(dialog.getByRole('heading', { name: `Repetition range for ${name}` })).toBeVisible()
  await expect(dialog.getByLabel('Lowest')).toBeFocused()
  await dialog.getByLabel('Lowest').fill('8')
  await dialog.getByLabel('Highest').fill('6')
  await dialog.getByRole('button', { name: 'Save range' }).click()
  await expect(dialog.getByRole('alert')).toHaveText('The lower bound must be below the upper bound.')
  await dialog.getByLabel('Highest').fill('12')
  await dialog.getByRole('button', { name: 'Save range' }).click()
  const row = page.getByRole('listitem').filter({ hasText: name })
  await expect(row).toContainText('8–12 reps')

  await row.getByRole('button', { name: `Change the range for ${name}` }).click()
  await dialog.getByLabel('Lowest').fill('5')
  await dialog.getByRole('button', { name: 'Save range' }).click()
  await expect(row).toContainText('5–12 reps')
  await row.getByRole('button', { name: `Remove the range for ${name}` }).click()
  await expect(row).toHaveCount(0)
  await expect(page.getByText(`${name} uses the default range again.`)).toBeVisible()
})

test('remembered names are listed, pointed to another exercise and forgotten', async ({ page, request }, testInfo) => {
  const first = await ownExercise(request, testInfo, 'named')
  const second = await ownExercise(request, testInfo, 'renamed')
  const written = `Zapis ${first.name}`
  const title = `Synthetic names ${testInfo.project.name} ${testInfo.retry}`
  const notes = `2.03 ${title}\n${written} 40x5`
  const choice = { name: written, exercise_id: first.id, remember: true }
  const imported = await request.post('/api/v1/notebook/import', {
    data: { text: notes, year: 2093, today: '2093-04-01', names: [choice] },
  })
  expect(imported.status(), await imported.text()).toBe(201)

  await page.goto('/#/settings/names')
  await expect(page.getByRole('heading', { name: 'Names remembered from notes' })).toBeFocused()
  const row = page.getByRole('list', { name: 'Names remembered from notes' }).getByRole('listitem').filter({ hasText: written })
  await expect(row).toContainText(first.name)
  await row.getByRole('button', { name: `Change the exercise for “${written}”` }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Search exercises').fill(second.name)
  await dialog.getByRole('button', { name: second.name, exact: true }).click()
  await expect(page.getByText(`“${written}” is now ${second.name} in your next import.`)).toBeVisible()
  await expect(row.getByText(second.name, { exact: true })).toBeVisible()
  await expectNoHorizontalOverflow(page)

  // From the import the names open beside it: the text stays, and the change counts when one comes back.
  await page.goto('/#/history/notebook')
  let asked = false
  page.on('dialog', (question) => { asked = true; void question.accept() })
  await page.getByRole('spinbutton', { name: 'Year', exact: true }).fill('2093')
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill(notes)
  await expect(page.getByText('1 name recognized. Check or change')).toBeVisible()
  const opened = page.waitForEvent('popup')
  await page.getByRole('link', { name: 'See and change remembered names' }).click()
  const names = await opened
  await names.getByRole('button', { name: `Forget “${written}”` }).click()
  await expect(names.getByRole('button', { name: `Forget “${written}”` })).toHaveCount(0)
  await names.close()
  await page.evaluate(() => window.dispatchEvent(new Event('focus')))
  await expect(page.getByRole('list', { name: 'Names to confirm' })).toContainText(written)
  await expect(page.getByRole('textbox', { name: 'Notebook text', exact: true })).toHaveValue(notes)
  expect(asked).toBe(false)
  await removeWorkouts(request, (workout) => workout.performed_on.startsWith('2093-'))
})

test('everything goes out in one file, and an import says first what it would add', async ({ page, request }, testInfo) => {
  const measured = `${2200 + 2 * testInfo.config.projects.findIndex((project) => project.name === testInfo.project.name)}-05-0${1 + testInfo.retry}`
  const created = await request.post('/api/v1/body-measurements', { data: { measured_on: measured, body_mass_kg: 77 } })
  expect(created.status(), await created.text()).toBe(201)
  const { id } = await created.json() as { id: string }

  await page.goto('/#/settings')
  const downloading = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Export everything' }).click()
  const download = await downloading
  expect(download.suggestedFilename()).toBe('ast-data.json')
  const file = testInfo.outputPath('ast-data.json')
  await download.saveAs(file)

  await page.getByRole('button', { name: 'Import a file' }).click()
  const dialog = page.getByRole('dialog', { name: 'Import all data' })
  const confirm = dialog.getByRole('button', { name: 'Import', exact: true })
  await expect(confirm).toBeDisabled()
  await dialog.getByLabel('Data file (.json)').setInputFiles(file)
  await expect(dialog.getByText('Everything in this file is here already.')).toBeVisible()
  await expect(confirm).toBeDisabled()

  // A value changed here since the export stays, and the table says that the file has another one.
  const changed = await request.put(`/api/v1/body-measurements/${id}`, { data: { measured_on: measured, body_mass_kg: 78 } })
  expect(changed.status(), await changed.text()).toBe(200)
  await dialog.getByLabel('Data file (.json)').setInputFiles([])
  await dialog.getByLabel('Data file (.json)').setInputFiles(file)
  await expect(dialog.getByText('There is nothing to add from this file.')).toBeVisible()
  await expect(dialog.getByRole('row').filter({ hasText: 'Body measurements' }).getByRole('cell').nth(3)).toHaveText('1')
  await expect(dialog.getByText('To have the version of the file, delete yours first')).toBeVisible()

  // What was deleted since the export comes back, and only that.
  expect((await request.delete(`/api/v1/body-measurements/${id}`)).status()).toBe(204)
  await dialog.getByLabel('Data file (.json)').setInputFiles([])
  await dialog.getByLabel('Data file (.json)').setInputFiles(file)
  const row = dialog.getByRole('row').filter({ hasText: 'Body measurements' })
  await expect(row.getByRole('cell').nth(1)).toHaveText('1')
  expect((await request.get('/api/v1/body-measurements')).ok()).toBe(true)
  await expectNoHorizontalOverflow(page)
  await confirm.click()
  await expect(page.getByText('Imported: body measurements 1.')).toBeVisible()
  const all = await (await request.get('/api/v1/body-measurements')).json() as { id: string }[]
  expect(all.map((item) => item.id)).toContain(id)
  expect((await request.delete(`/api/v1/body-measurements/${id}`)).status()).toBe(204)

  await page.getByRole('button', { name: 'Import a file' }).click()
  await dialog.getByLabel('Data file (.json)').setInputFiles({ name: 'other.json', mimeType: 'application/json', buffer: Buffer.from('{}') })
  await expect(dialog.getByRole('alert')).toHaveText('This is not a file of the export of all data.')
})

test('settings count the data for the next stages, numbers only', async ({ page, request }) => {
  const { counts } = await (await request.get('/api/v1/data-progress')).json() as {
    counts: { key: string; recorded: number; needed: number; missing: number }[]
  }
  await page.goto('/#/settings')
  const section = page.getByRole('region', { name: 'Data for the next stages' })
  const rows = section.locator('tbody').getByRole('row')
  await expect(rows).toHaveCount(counts.length)
  expect(counts.map((item) => item.needed)).toEqual([24, 8, 30, 20, 10, 10, 20, 2])
  const first = rows.filter({ hasText: 'Workouts with RIR' })
  await expect(first.getByRole('cell').nth(1)).toHaveText('24')
  await expect(rows.last()).toContainText('Lighter weeks, or breaks of at least 7 days')
  const proposals = rows.filter({ hasText: 'Accepted proposals with a workout after them (' })
  await expect(proposals).toHaveCount(1)
  // With no proposal to count, their row names the profile in use, also after a change on this page.
  if (counts.find((item) => item.key === 'proposals_with_outcome')!.recorded === 0) {
    await expect(proposals).toContainText('(Hybrid)')
    await page.getByRole('radio', { name: /^Maintenance/ }).check()
    await page.getByRole('button', { name: 'Use Maintenance' }).click()
    await expect(proposals).toContainText('(Maintenance)')
  }
  // Also on a phone narrower than the one of this project, such as an iPhone.
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: 664 })
    await expectNoHorizontalOverflow(page)
  }
})
