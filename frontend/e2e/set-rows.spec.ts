import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { removeWorkouts, runLabel } from './isolation'

// Synthetic workouts: one set in one row of the workout form.
const row = (page: Page, number: number) => page.getByRole('group', { name: `Set ${number}`, exact: true })
const weight = (page: Page, number: number) => row(page, number).getByRole('spinbutton', { name: 'Weight (kg)', exact: true })
const reps = (page: Page, number: number) => row(page, number).getByRole('spinbutton', { name: 'Reps', exact: true })
const search = (page: Page) => page.getByLabel('Search exercises', { exact: true })

test.afterEach(async ({ request }, testInfo) => {
  await removeWorkouts(request, ({ title }) => title === `Synthetic rows (${runLabel(testInfo)})`)
})

async function pick(page: Page, typed: string, name: string) {
  await search(page).fill(typed)
  await page.getByRole('button', { name, exact: true }).click()
}

test('sets are entered with the keyboard, one row after another', async ({ page }, testInfo) => {
  const title = `Synthetic rows (${runLabel(testInfo)})`
  await page.goto('/#/workouts/new')
  await page.getByLabel('Workout name', { exact: true }).fill(title)
  await pick(page, 'barbell bench', 'Barbell Bench Press')
  await page.getByRole('button', { name: 'Add set', exact: true }).click()
  // On a phone the focus stays, because it would open the keyboard.
  if (testInfo.project.name === 'desktop') await expect(weight(page, 1)).toBeFocused()

  await weight(page, 1).fill('80')
  // The repetitions are still missing, so Enter goes there and not to another set.
  await weight(page, 1).press('Enter')
  await expect(reps(page, 1)).toBeFocused()
  await page.keyboard.type('8')
  await page.keyboard.press('Enter')
  await expect(weight(page, 2)).toBeFocused()
  await page.keyboard.type('80')
  await page.keyboard.press('Tab')
  await page.keyboard.type('7')
  await page.keyboard.press('Tab')
  await page.keyboard.type('1.5')
  await page.keyboard.press('Enter')
  await expect(weight(page, 3)).toBeFocused()
  // Going back to a set and on again adds nothing.
  await reps(page, 1).press('Enter')
  await expect(weight(page, 2)).toBeFocused()
  await expect(row(page, 4)).toHaveCount(0)

  // An incomplete number has no value yet, but something was typed: the set stays.
  await weight(page, 3).focus()
  await page.keyboard.type('8e')
  await page.keyboard.press('Enter')
  await expect(row(page, 3)).toHaveCount(1)
  await expect(weight(page, 3)).toBeFocused()
  await weight(page, 3).fill('')

  // Enter in the empty last set removes it and goes on to the next exercise. Nothing was saved on the way.
  await weight(page, 3).press('Enter')
  await expect(row(page, 3)).toHaveCount(0)
  await expect(search(page)).toBeFocused()
  await expect(page).toHaveURL(/#\/workouts\/new$/)

  await page.getByRole('button', { name: 'Finish workout', exact: true }).click()
  await expect(page.getByRole('region', { name: 'After this workout', exact: true })).toBeVisible()
  const workouts = await (await page.request.get('/api/v1/workouts')).json() as { id: string; title: string }[]
  const { id } = workouts.find((workout) => workout.title === title)!
  const saved = await (await page.request.get(`/api/v1/workouts/${id}`)).json() as { exercises: { sets: object[] }[] }
  expect(saved.exercises[0].sets).toMatchObject([
    { weight_kg: 80, repetitions: 8, rir: null }, { weight_kg: 80, repetitions: 7, rir: 1.5 },
  ])
})

test('every field of a set is within reach, and a filled one is never hidden', async ({ page }, testInfo) => {
  await page.goto('/#/workouts/new')
  await pick(page, 'barbell bench', 'Barbell Bench Press')
  await page.getByRole('textbox', { name: 'Quick entry', exact: true }).fill('80x8, 7, 6 (slow bar)')
  await page.getByRole('button', { name: 'Add 3 sets', exact: true }).click()
  await expect(row(page, 3)).toBeVisible()
  const notes = (number: number) => row(page, number).getByRole('textbox', { name: 'Set notes', exact: true })
  const details = (number: number) => row(page, number).getByRole('button', { name: 'Set details', exact: true })
  await expect(notes(3)).toHaveValue('slow bar')
  await expect(notes(3)).toBeVisible()

  if (testInfo.project.name === 'desktop') {
    // Everything is in one row: the whole set is hardly higher than a field.
    for (const number of [1, 2, 3]) {
      await expect(notes(number)).toBeVisible()
      await expect(details(number)).toBeHidden()
      expect((await row(page, number).boundingBox())!.height).toBeLessThan(60)
    }
  } else {
    await expect(notes(1)).toBeHidden()
    await details(1).click()
    await expect(details(1)).toHaveAttribute('aria-expanded', 'true')
    await expect(row(page, 1).getByRole('combobox', { name: 'Set type', exact: true })).toBeVisible()
    await details(1).click()
    await expect(notes(1)).toBeHidden()
    // Nothing folds under the cursor when the last filled field is emptied.
    await notes(3).fill('')
    await expect(notes(3)).toBeFocused()
    await expect(notes(3)).toBeVisible()
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true)

  await row(page, 2).getByRole('button', { name: 'Remove set', exact: true }).click()
  await expect(row(page, 3)).toHaveCount(0)
  await expect(reps(page, 2)).toHaveValue('6')
  if (testInfo.project.name === 'desktop') await expect(weight(page, 2)).toBeFocused()
})
