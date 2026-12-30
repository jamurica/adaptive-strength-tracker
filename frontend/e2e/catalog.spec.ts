import { expect, test } from '@playwright/test'
import { runLabel } from './isolation'

test('reviews a logged provisional exercise and resolves its new alias', async ({ page }, testInfo) => {
  const suffix = runLabel(testInfo)
  const title = `Synthetic catalog session (${suffix})`
  const original = `Synthetic Pendulum Reach (${suffix})`
  const canonical = `Synthetic Pivot Reach (${suffix})`
  const alias = `QAVecturion-${suffix}`
  const search = page.getByRole('searchbox', { name: 'Search exercises', exact: true })

  await page.goto('/')
  await page.getByRole('link', { name: 'Enter workout', exact: true }).click()
  await page.getByRole('textbox', { name: 'Workout name', exact: true }).fill(title)
  await search.fill(original)
  await page.getByRole('button', { name: `Add unrecognized exercise “${original}”`, exact: true }).click()
  await expect(page.getByRole('heading', { name: original, exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Add set', exact: true }).click()
  await page.getByRole('spinbutton', { name: 'Reps', exact: true }).fill('6')
  await page.getByRole('button', { name: 'Save draft', exact: true }).click()
  await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible()

  if (testInfo.project.name === 'desktop') {
    // The message stands below the navigation and covers none of its links, also in a window 720 px high.
    const [last, message] = await Promise.all([page.locator('.navigation a').last().boundingBox(), page.locator('.notification').boundingBox()])
    expect(last!.y + last!.height).toBeLessThanOrEqual(message!.y)
  }
  await page.getByRole('link', { name: 'Administration', exact: true }).click()
  const pending = page.getByRole('listitem').filter({ has: page.getByText(original, { exact: true }) })
  await pending.getByRole('button', { name: 'Review', exact: true }).click()
  const approval = page.getByRole('dialog', { name: 'Approve exercise', exact: true })
  await expect(approval.getByRole('textbox', { name: 'Canonical name', exact: true })).toBeFocused()
  await approval.getByRole('textbox', { name: 'Canonical name', exact: true }).fill(canonical)
  const muscle = approval.getByRole('combobox', { name: 'Muscle', exact: true })
  const role = approval.getByRole('combobox', { name: 'Role', exact: true })
  await muscle.selectOption({ label: 'Quadriceps' })
  await approval.getByRole('button', { name: 'Add muscle', exact: true }).click()
  await muscle.selectOption({ label: 'Glutes' })
  await role.selectOption('secondary')
  await approval.getByRole('button', { name: 'Add muscle', exact: true }).click()
  await approval.getByRole('spinbutton', { name: 'Glutes weight', exact: true }).fill('0.25')
  await approval.getByRole('button', { name: 'Approve exercise', exact: true }).click()
  await expect(approval).toBeHidden()
  await expect(pending).toHaveCount(0)

  await search.fill(canonical)
  await page.getByRole('combobox', { name: 'Select an exercise', exact: true }).selectOption({ label: canonical })
  await page.getByRole('textbox', { name: 'Alias name', exact: true }).fill(alias)
  await page.getByRole('button', { name: 'Add alias', exact: true }).click()
  await expect(page.getByText(alias, { exact: true })).toBeVisible()
  await expect(page.getByRole('combobox', { name: 'Quadriceps role', exact: true })).toHaveValue('primary')
  await page.getByRole('combobox', { name: 'Glutes role', exact: true }).selectOption('primary')
  await page.getByRole('button', { name: 'Remove Quadriceps', exact: true }).click()
  await page.getByRole('button', { name: 'Save muscles', exact: true }).click()
  await expect(page.getByText(`Muscles for “${canonical}” saved.`, { exact: true })).toBeVisible()

  await page.getByRole('link', { name: 'Exercise library', exact: true }).click()
  await search.fill(alias)
  const official = page.getByRole('listitem').filter({
    has: page.getByRole('heading', { name: canonical, exact: true }),
  })
  await expect(official).toBeVisible()
  await expect(official.getByText('Awaiting review', { exact: true })).toHaveCount(0)
  // The custom weight survives the role change; the removed muscle is gone.
  await expect(official.getByText('Glutes (0.25)', { exact: true })).toBeVisible()
  await expect(official.getByText(/Quadriceps/)).toHaveCount(0)

  await page.getByRole('link', { name: 'History', exact: true }).click()
  await page.getByRole('link', { name: title, exact: true }).click()
  await expect(page.getByRole('heading', { name: canonical, exact: true })).toBeVisible()
  await expect(page.getByText(`Logged as ${original}`, { exact: true })).toBeVisible()
  await expect(page.getByRole('spinbutton', { name: 'Reps', exact: true })).toHaveValue('6')
})

test('narrows the library and finds an exercise by a Polish name', async ({ page }, testInfo) => {
  const suffix = runLabel(testInfo)
  await page.goto('/#/exercises')
  const cards = page.locator('.collection-card')
  const card = (name: string) => cards.filter({ has: page.getByRole('heading', { name, exact: true }) })
  const search = page.getByRole('searchbox', { name: 'Search exercises', exact: true })
  const muscle = page.getByRole('combobox', { name: 'Primary muscle', exact: true })
  const equipment = page.getByRole('combobox', { name: 'Equipment type', exact: true })
  const count = page.getByText(/^\d+ exercises?$/)

  // The whole catalog, and not only its first hundred.
  await expect(card('Weighted Pull-Up')).toBeVisible()
  expect(Number((await count.innerText()).split(' ')[0])).toBeGreaterThan(120)
  await expect(count).toHaveText(`${await cards.count()} exercises`)

  await muscle.selectOption({ label: 'Adductors' })
  await expect(card('Cable Hip Adduction')).toBeVisible()
  await expect(card('Barbell Bench Press')).toHaveCount(0)
  await equipment.selectOption('machine')
  await expect(card('Machine Hip Adduction')).toBeVisible()
  await expect(card('Cable Hip Adduction')).toHaveCount(0)

  // The filters stay during a search.
  await search.fill('lydki')
  await expect(page.getByText('No exercises match your search.', { exact: true })).toBeVisible()
  await muscle.selectOption('')
  await expect(card('Machine Seated Calf Raise')).toBeVisible()
  await card('Machine Seated Calf Raise').getByText('Other names and details', { exact: true }).click()
  await expect(card('Machine Seated Calf Raise').getByText(/łydki|palce/i).first()).toBeVisible()
  await equipment.selectOption('')
  await search.fill('')

  // An exercise of the own workouts.
  const title = `Synthetic library session (${suffix})`
  await page.goto('/')
  await page.getByRole('link', { name: 'Enter workout', exact: true }).click()
  await page.getByRole('textbox', { name: 'Workout name', exact: true }).fill(title)
  await search.fill('unoszenie nog w zwisie')
  await page.getByRole('button', { name: /Hanging Leg Raise/ }).click()
  await page.getByRole('button', { name: 'Add set', exact: true }).click()
  await page.getByRole('spinbutton', { name: 'Reps', exact: true }).fill('9')
  await page.getByRole('button', { name: 'Save draft', exact: true }).click()
  await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Exercise library', exact: true }).click()
  await page.getByRole('checkbox', { name: 'Only exercises from my workouts', exact: true }).check()
  await expect(card('Hanging Leg Raise')).toBeVisible()
  await expect(card('Ab Wheel Rollout')).toHaveCount(0)
})
