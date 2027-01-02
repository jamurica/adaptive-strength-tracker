import { readdirSync, readFileSync, statSync } from 'node:fs'
import { homedir, hostname, userInfo } from 'node:os'
import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import type { DemoIndex } from '../src/demo/answers'
import { copy } from '../src/demo/copy'
import { links } from '../src/navigation'
import { Crawler, kindOfRoute } from './crawl'
import { api, hurry, routesFile, site } from './site'

// AST_DEMO_URL names a published demo. It has no backend to compare with.
const published = Boolean(process.env.AST_DEMO_URL)
const note = (page: Page) => page.locator('.demo-note')
const settled = (page: Page) => expect(page.locator('.loading, .demo-wait')).toHaveCount(0)

/** Errors of the page, and requests that leave the folder of the demo. Both stay empty. */
function watch(page: Page, home: string) {
  const problems: string[] = []
  page.on('pageerror', (error) => problems.push(`${page.url()}: ${error.message}`))
  page.on('console', (message) => { if (message.type() === 'error') problems.push(`${page.url()}: ${message.text()}`) })
  page.on('request', (request) => {
    if (!request.url().startsWith(home) && !request.url().startsWith('blob:')) problems.push(`Request to ${request.url()}`)
  })
  page.on('response', (response) => { if (!response.ok()) problems.push(`${response.status()} ${response.url()}`) })
  return problems
}

const json = async <T>(path: string) => await (await fetch(api + path)).json() as T

async function exerciseId(page: Page, name: string): Promise<string> {
  const index = await (await page.request.get('demo/index.json')).json() as DemoIndex
  const library = await (await page.request.get(`demo/${index.answers['GET /exercises?limit=500&q=']}`)).json() as { id: string; canonical_name: string }[]
  return library.find((item) => item.canonical_name === name)!.id
}

test('every page opens from the files, without an error, a hole or a request elsewhere', async ({ browser, baseURL }, testInfo) => {
  test.setTimeout(300_000)
  const routes = JSON.parse(readFileSync(routesFile, 'utf8')) as string[]
  const context = await browser.newContext(testInfo.project.use)
  const problems: string[][] = []
  const pages = await Promise.all(Array.from({ length: 3 }, async () => {
    const page = await context.newPage()
    await hurry(page)
    problems.push(watch(page, baseURL!))
    await page.goto('.')
    return page
  }))
  const wrong: string[] = []
  const crawler = new Crawler(routes, {
    lookOnly: true,
    onPage: async (page, route) => {
      const found = await page.evaluate(() => ({
        title: document.querySelector('h1')?.textContent,
        length: document.querySelector('main')!.innerText.length,
        notes: document.querySelectorAll('.demo-note').length,
        alerts: [...document.querySelectorAll('[role=alert]')].map((item) => item.textContent),
        wide: document.documentElement.scrollWidth > window.innerWidth,
      }))
      // A planned workout would be kept in the browser while it is logged set by set.
      const notes = kindOfRoute(route) === '#/train/:id' ? 1 : 0
      if (!found.title || found.title === 'Page not found' || found.length < 60 || found.notes !== notes || found.alerts.length || found.wide) {
        wrong.push(`${route}: ${JSON.stringify(found)}`)
      }
    },
  })
  await crawler.run(pages)
  expect(wrong).toEqual([])
  expect(problems.flat()).toEqual([])
  expect([...crawler.seen].filter((route) => !routes.includes(route))).toEqual([])
  expect(routes.length).toBeGreaterThan(300)
  await context.close()
})

test('exercises, months, modules and filters can be switched', async ({ page, baseURL }) => {
  const problems = watch(page, baseURL!)
  await page.goto('.')
  await expect(page.locator('.next-summary li')).toHaveCount(5)

  await page.goto(`.${links.library}`)
  await page.getByRole('searchbox', { name: 'Search exercises' }).fill('Bench pr')
  await expect(page.getByRole('heading', { name: 'Barbell Bench Press', exact: true })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Leg Press', exact: true })).toHaveCount(0)

  await page.goto(`.${links.records(await exerciseId(page, 'Barbell Back Squat'))}`)
  for (const period of ['30', '365', 'all']) {
    await page.getByRole('combobox', { name: 'Period' }).selectOption(period)
    await settled(page)
    await expect(page.locator('.records-group').first()).toBeVisible()
  }
  await page.getByRole('link', { name: 'Strength chart' }).click()
  await expect(page.locator('.recharts-line').first()).toBeVisible()

  await page.goto(`.${links.month('2026-11')}`)
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await page.getByRole('combobox', { name: 'Month' }).selectOption('2026-10')
  await expect(page).toHaveURL(/#\/history\/month\/2026-10$/)
  await settled(page)
  await expect(page.locator('.month-rules')).toBeVisible()

  await page.goto(`.${links.nextWorkout}`)
  const items = page.getByRole('region', { name: 'Proposed exercises' })
  await expect(items.getByRole('heading', { name: 'C Upper B', level: 2 })).toBeVisible()
  await expect(items).toContainText('Dec 16, 2026')
  await page.getByRole('combobox', { name: 'Module' }).selectOption('D')
  await expect(items.getByRole('heading', { name: 'D Lower B', level: 2 })).toBeVisible()
  await expect(items).toContainText('Barbell Deadlift')

  await page.goto(`.${links.analyticsMap}`)
  await page.getByRole('combobox', { name: 'Period' }).selectOption('28')
  await settled(page)
  await expect(page.getByRole('group', { name: 'Body regions, front view', exact: true })).toBeVisible()
  await page.goto(`.${links.cardio}`)
  await page.getByRole('combobox', { name: 'Kind' }).first().selectOption('pool')
  await settled(page)
  await expect(page.locator('.recharts-bar').first()).toBeVisible()

  await expect(note(page)).toHaveCount(0)
  expect(problems).toEqual([])
})

test('the plan is shown over 8 weeks in every scenario', async ({ page, baseURL }) => {
  const problems = watch(page, baseURL!)
  await page.goto(`.${links.myPlan}`)
  await page.locator('.own-plans').getByRole('button', { name: /^Preview 8 weeks: / }).click()
  const panel = page.locator('.plan-preview')
  const bench = panel.getByRole('row', { name: /Barbell Bench Press/ }).first()
  const rises = panel.getByRole('region', { name: 'When the load changes' }).getByRole('listitem').filter({ hasText: 'Barbell Bench Press' }).first()
  const shown: string[] = []
  for (const perWeek of ['2', '3', '4']) {
    await panel.getByLabel('Workouts a week').selectOption(perWeek)
    for (const scenario of ['as_aimed', 'missed_reps', 'week_off']) {
      await panel.getByLabel('Assume').selectOption(scenario)
      await expect(panel.locator('.preview-sentence')).toContainText(`${perWeek} workouts a week`)
      await expect(panel.getByRole('table')).toHaveCount(4)
      await expect(panel.getByRole('columnheader', { name: 'Week 5 off' })).toHaveCount(scenario === 'week_off' ? 4 : 0)
      // Module C comes first, so with two workouts a week the bench of module A is not in week 1.
      await expect(bench.getByRole('cell').nth(perWeek === '2' ? 1 : 0)).toContainText('92.5 × ')
      shown.push(await rises.innerText())
    }
  }
  // With missing repetitions the load rises less often than with every set as aimed.
  expect(shown[6].split(' · ').length).toBeGreaterThan(shown[7].split(' · ').length)
  await expect(panel.getByRole('region', { name: 'Target loads' }).getByRole('listitem')).toHaveCount(3)
  await expect(note(page)).toHaveCount(0)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  expect(problems).toEqual([])
})

test('a year shows its days, and any of them opens', async ({ page, isMobile, baseURL }) => {
  const problems = watch(page, baseURL!)
  await page.goto(`.${links.year()}`)
  await expect(page.locator('.year-facts dd')).toHaveText(['73', '20', '824', '18'])
  const days = page.locator('.year-grid a')
  await expect(days).toHaveCount(350)
  const both = page.locator('[data-day="2026-12-15"]')
  if (isMobile) {
    await both.tap()
    const line = page.locator('.year-day')
    await expect(line).toContainText('1 workout with 12 counted sets · 1 cardio entry')
    // Below the bar of the demo, not behind it.
    const [top, bar] = [(await line.boundingBox())!.y, (await page.locator('.demo-bar').boundingBox())!.height]
    expect(top).toBeGreaterThanOrEqual(bar - 1)
    await both.tap()
  } else await both.click()
  await expect(page.locator('.history-row')).toHaveCount(1)
  await expect(page.getByRole('region', { name: 'Cardio' })).toBeVisible()
  // The recording has opened one day only. The others need nothing more.
  await page.goto(`.${links.historyDay('2026-08-04')}`)
  await settled(page)
  await expect(page.locator('.history-row')).toHaveCount(1)
  await expect(note(page)).toHaveCount(0)
  expect(problems).toEqual([])
})

test('saving and an unprepared choice give a calm note with the way to install AST', async ({ page, context, baseURL }) => {
  const problems = watch(page, baseURL!)
  // The notes typed below are left unsaved.
  page.on('dialog', (dialog) => void dialog.accept())
  const answered = async (text: string) => {
    await expect(note(page)).toHaveCount(1)
    await expect(note(page)).toContainText(text)
    await expect(note(page).getByRole('link', { name: copy.install })).toHaveAttribute('href', /github\.com\/jamurica\/adaptive-strength-tracker#try-it$/)
    await expect(page.getByRole('alert')).toHaveCount(0)
  }
  await page.goto(`.${links.body}`)
  await settled(page)
  const before = await page.locator('main li').count()
  await page.getByRole('button', { name: 'Add measurement' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('spinbutton').first().fill('80')
  await dialog.locator('button[type=submit]').click()
  await answered(copy.notSaved)
  await dialog.getByRole('button', { name: 'Cancel' }).click()
  expect(await page.locator('main li').count()).toBe(before)

  // Every way to start a workout: nothing opens that would pretend to keep the sets.
  await page.goto(`.${links.train}`)
  for (const start of await page.locator('.train-starts button').all()) {
    await start.click()
    await answered(copy.notSaved)
    await expect(page).toHaveURL(/#\/train$/)
  }

  await page.goto(`.${links.nextWorkout}`)
  await page.getByRole('button', { name: 'Accept', exact: true }).click()
  await answered(copy.notSaved)
  await page.getByLabel('Workout date').fill('2027-02-03')
  await expect(note(page).filter({ hasText: copy.notPrepared })).toBeVisible()
  await page.getByRole('button', { name: copy.openAgain }).click()
  await expect(page.getByRole('heading', { name: 'C Upper B', level: 2 })).toBeVisible()
  await expect(note(page)).toHaveCount(0)

  await page.goto(`.${links.notebookImport}`)
  await page.getByRole('textbox', { name: 'Notebook text', exact: true }).fill('01.01\nBench press 80x8')
  await answered(copy.notPrepared)
  await page.goto(`.${links.library}`)
  await page.getByRole('searchbox', { name: 'Search exercises' }).fill('zzzz')
  await answered(copy.notPrepared)

  expect(await page.evaluate(() => ({ local: localStorage.length, session: sessionStorage.length }))).toEqual({ local: 0, session: 0 })
  expect(await context.cookies()).toEqual([])
  expect(problems).toEqual([])
})

test('the bar is always there, and everything works from the keyboard and after a reload', async ({ page, isMobile, browserName, baseURL }) => {
  const problems = watch(page, baseURL!)
  await page.goto('.')
  const bar = page.getByRole('complementary', { name: copy.bar })
  await expect(bar).toContainText(copy.data)
  await expect(bar.getByRole('link', { name: copy.repository })).toHaveAttribute('href', 'https://github.com/jamurica/adaptive-strength-tracker')
  await settled(page)
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight))
  await expect(bar).toBeInViewport({ ratio: 1 })
  // Two lines on every phone, also a small one: the pages leave room for no more.
  const screen = page.viewportSize()!
  for (const width of isMobile ? [320, 360, 375, 390, screen.width] : [screen.width]) {
    await page.setViewportSize({ ...screen, width })
    expect((await bar.boundingBox())!.height, `${width} px`).toBeLessThanOrEqual(isMobile ? 61 : 41)
  }

  for (const [name, heading] of [[copy.goal, 'Barbell Bench Press'], [copy.month, /November 2026/], [copy.nextWorkout, 'Next workout']] as const) {
    const link = bar.getByRole('link', { name, exact: true })
    await link.focus()
    await page.keyboard.press('Enter')
    await expect(page.locator('main')).toContainText(heading)
    await settled(page)
    await expect(note(page)).toHaveCount(0)
    await page.reload()
    await expect(page.locator('main')).toContainText(heading)
  }
  // Safari on a Mac and a phone goes to links only with a setting.
  if (browserName === 'chromium' && !isMobile) {
    await page.goto('about:blank')
    await page.goto('.')
    await settled(page)
    await page.keyboard.press('Tab')
    await expect(bar.getByRole('link').first()).toBeFocused()
    for (let step = 0; step < 4; step += 1) await page.keyboard.press('Tab')
    await expect(page.getByRole('link', { name: 'Skip to main content' })).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.locator('main')).toBeFocused()
    // What has the focus is never below the bar.
    for (let step = 0; step < 25; step += 1) {
      await page.keyboard.press(step < 12 ? 'Tab' : 'Shift+Tab')
      const [top, edge] = await page.evaluate(() => {
        const inBar = document.activeElement!.closest('.demo-bar')
        return [inBar ? 999 : document.activeElement!.getBoundingClientRect().top, document.querySelector('.demo-bar')!.getBoundingClientRect().bottom]
      })
      expect(top).toBeGreaterThanOrEqual(edge - 1)
    }
  }
  expect(problems).toEqual([])
})

test('an export gives a file with the artificial data', async ({ page, browserName }) => {
  test.skip(browserName === 'webkit', 'Playwright gives no files of WebKit for an address made in the page.')
  await page.goto(`.${links.history}`)
  const download = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Export CSV' }).click()
  expect((await download).suggestedFilename()).toBe('workouts.csv')
  expect(readFileSync(await (await download).path(), 'utf8')).toContain('Synthetic · Upper A')
})

test('the first opening is small', async ({ page }, testInfo) => {
  await page.goto('.', { waitUntil: 'networkidle' })
  await expect(page.locator('.overview-panel')).toBeVisible()
  const { bytes, files, shown } = await page.evaluate(() => {
    const entries = [...performance.getEntriesByType('navigation'), ...performance.getEntriesByType('resource')] as PerformanceResourceTiming[]
    return {
      bytes: entries.reduce((sum, entry) => sum + entry.encodedBodySize, 0),
      files: entries.length,
      shown: Math.round(Math.max(...entries.map((entry) => entry.responseEnd))),
    }
  })
  console.log(`${testInfo.project.name}: ${Math.round(bytes / 1024)} KB in ${files} files, the last answer after ${shown} ms`)
  expect(bytes).toBeLessThan(350 * 1024)
})

test.describe('the backend on the same database', () => {
  test.skip(published, 'A published demo has no backend.')

  test('agrees with the numbers on the pages', async ({ page }) => {
    await page.goto('.')
    const dashboard = await json<Record<string, number>>('/dashboard?as_of=2026-12-16')
    await expect(page.locator('.metrics').first().locator('.metric-value')).toHaveText(['completed_workouts', 'logged_sets', 'draft_workouts'].map((name) => dashboard[name].toLocaleString('en')))

    const { proposal } = await json<{ proposal: { items: { load_kg: number | null; sets: number; rep_low: number; rep_high: number; group: { exercise_name: string } }[] } }>('/planning/next-workout')
    const lines = page.locator('.next-summary li')
    await expect(lines).toHaveCount(proposal.items.length)
    expect(proposal.items.filter((item) => item.load_kg).length).toBeGreaterThan(2)
    for (const [position, item] of proposal.items.entries()) {
      await expect(lines.nth(position)).toContainText(item.group.exercise_name)
      await expect(lines.nth(position)).toContainText(`${item.sets} sets × ${item.rep_low}–${item.rep_high} reps`)
      if (item.load_kg) await expect(lines.nth(position)).toContainText(new RegExp(`(?<![\\d.])${item.load_kg} kg`))
    }

    const id = await exerciseId(page, 'Barbell Bench Press')
    const { groups } = await json<{ groups: { sessions: { best_load: { value_kg: number } | null }[] }[] }>(`/exercises/${id}/session-bests?as_of=2026-12-16&window=all`)
    const heaviest = Math.max(...groups.flatMap((group) => group.sessions.map((session) => session.best_load?.value_kg ?? 0)))
    await page.goto(`.${links.records(id)}`)
    expect(heaviest).toBeGreaterThan(50)
    await expect(page.getByRole('row').filter({ hasText: /^Heaviest/ }).first()).toContainText(new RegExp(`(?<![\\d.])${heaviest} kg`))

    const goals = await json<{ id: string }[]>('/goals?as_of=2026-12-16')
    await page.goto(`.${links.goals}`)
    await expect(page.locator('main a[href^="#/goals/"]')).toHaveCount(goals.length)
    const workouts = await json<{ performed_on: string; status: string }[]>('/workouts')
    await page.goto(`.${links.month('2026-11')}`)
    const november = workouts.filter((item) => item.status === 'completed' && item.performed_on.startsWith('2026-11')).length
    expect(november).toBeGreaterThan(5)
    await expect(page.getByRole('row', { name: /^Workouts/ }).first().getByRole('cell').first()).toHaveText(String(november))
  })

  test('still gives the answers that were saved', async ({ page }, testInfo) => {
    test.skip(testInfo.project.name !== 'desktop', 'The files are the same for every screen.')
    test.setTimeout(90_000)
    const index = await (await page.request.get('demo/index.json')).json() as DemoIndex
    const keys = Object.keys(index.answers).filter((key) => key.startsWith('GET ') && !key.includes('/transfer/'))
    // One of every kind, and every 30th of the many combinations.
    const some = keys.filter((key, position) => position % 30 === 0 || !/^GET .(exercises|workouts)\/|exercises=/.test(key))
    for (const key of some) {
      expect(await json(key.slice(4)), key).toEqual(JSON.parse(readFileSync(`${site}demo/${index.answers[key]}`, 'utf8')))
    }
    const results = JSON.parse(readFileSync(`${site}demo/search.json`, 'utf8')) as Record<string, number[]>
    const library = await json<{ id: string }[]>('/exercises?limit=500&q=')
    for (const words of ['b', 'bench', 'barbell ro', 'curl', 'dip', 'low', 'pull u', 'triceps', 'wyc']) {
      const found = await json<{ id: string }[]>(`/exercises?q=${encodeURIComponent(words)}&limit=500`)
      expect(results[words]?.map((place) => library[place].id), words).toEqual(found.map((item) => item.id))
    }
  })
})

test('the files hold only artificial records, and nothing of the computer that made them', ({ browserName }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop' || browserName !== 'chromium', 'The files are the same for every screen.')
  const files = (readdirSync(site, { recursive: true }) as string[]).filter((name) => statSync(site + name).isFile())
  expect(files.length).toBeGreaterThan(1000)
  // The user name "runner" of GitHub is also a word, so there only its folder counts.
  const names = [hostname(), homedir(), process.cwd(), ...(process.env.CI ? [] : [userInfo().username])]
  const traces = new RegExp([
    ...names.flatMap((name) => [name, name.replaceAll('\\', '/')]).map((name) => name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')),
    String.raw`[A-Za-z]:\\\\?[A-Za-z]`, '/home/', '/Users/', String.raw`\.sqlite`, 'AppData', String.raw`[\w.+-]+@[\w-]+\.(?:com|eu|org|net|pl)\b`,
  ].join('|'), 'i')
  const found: string[] = []
  const notes = new Set<string>()
  const titles = new Set<string>()
  const places = new Set<string>()
  const collect = (value: unknown) => {
    if (Array.isArray(value)) value.forEach(collect)
    else if (value && typeof value === 'object') {
      for (const [name, item] of Object.entries(value)) {
        if (name === 'notes' && typeof item === 'string') notes.add(item)
        else if (/^(workout_)?title$|^plan_name$/.test(name) && typeof item === 'string') titles.add(item)
        else if (/^(gym_name|equipment_name)$/.test(name) && typeof item === 'string') places.add(item)
        else collect(item)
      }
    }
  }
  for (const name of files) {
    const text = readFileSync(site + name, 'utf8')
    const trace = traces.exec(text)
    if (trace) found.push(`${name}: …${text.slice(Math.max(0, trace.index - 40), trace.index + 60)}…`)
    if (/^demo[\\/].*\.json$/.test(name)) collect(JSON.parse(text))
  }
  expect(found).toEqual([])
  expect([...notes]).toEqual(['Synthetic demo data. Not a real training log.'])
  expect([...titles].filter((title) => !title.startsWith('Synthetic · '))).toEqual([])
  expect([...places].filter((place) => !/^(Demo |Synthetic demo gym$)/.test(place))).toEqual([])
  expect(titles.size).toBeGreaterThan(4)
})
