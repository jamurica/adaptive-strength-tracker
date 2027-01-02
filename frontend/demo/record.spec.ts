import { createHash } from 'node:crypto'
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { expect, test } from '@playwright/test'
import { links } from '../src/navigation'
import { requestKey, searchFile } from '../src/demo/answers'
import type { DemoIndex } from '../src/demo/answers'
import { Crawler } from './crawl'
import { api, backend, examples, hurry, routesFile, site, startRoutes, unreachedPages } from './site'

interface Answer { status: number; text: string; type: string }

const tabs = 6

test('the answers of the demo are recorded from its pages', async ({ browser, baseURL }) => {
  test.setTimeout(600_000)
  const about = await (await fetch(`${backend}/online-demo`)).json() as Pick<DemoIndex, 'today' | 'goal'> & { search: Record<string, number[]> }
  const { search, ...fixed } = about
  const answers = new Map<string, Promise<Answer>>()

  async function ask(method: string, path: string, body: string | null): Promise<Answer> {
    const response = await fetch(api + path, { method, body, headers: body === null ? {} : { 'Content-Type': 'application/json' } })
    return { status: response.status, text: await response.text(), type: response.headers.get('content-type') ?? '' }
  }

  const context = await browser.newContext()
  const pages = await Promise.all(Array.from({ length: tabs }, async () => {
    const page = await context.newPage()
    await hurry(page)
    await page.route('**/demo/index.json', (route) => route.fulfill({ json: { ...fixed, answers: {}, live: true } }))
    await page.route('**/demo/live', async (route) => {
      const { method, path, body } = route.request().postDataJSON() as { method: string; path: string; body: string | null }
      const key = requestKey(method, path, body)
      if (!answers.has(key)) answers.set(key, ask(method, path, body))
      const { status, text, type } = await answers.get(key)!
      // The page may have gone on without this answer.
      await route.fulfill({ status, body: text, contentType: type }).catch(() => {})
    })
    await page.goto(baseURL!)
    return page
  }))

  const more = await examples()
  const crawler = new Crawler([...startRoutes, links.goal(about.goal), ...Object.values(more)], { onPage: () => {} })
  await crawler.run(pages)
  expect(unreachedPages(crawler.seen), 'No link leads to these pages of src/navigation.ts: add an example in demo/site.ts').toEqual([])
  for (const address of crawler.downloads) {
    const path = address.replace(/^\/api\/v1/, '')
    answers.set(requestKey('GET', path), ask('GET', path, null))
  }
  const slowest = [...crawler.times].sort(([, first], [, second]) => second - first).slice(0, 6)
  console.log(`Seconds of ${tabs} tabs: ${slowest.map(([kind, time]) => `${kind} ${Math.round(time / 1000)}`).join(', ')}`)
  await context.close()

  const folder = `${site}demo/`
  rmSync(folder, { recursive: true, force: true })
  mkdirSync(folder, { recursive: true })
  const index: DemoIndex = { ...fixed, answers: {} }
  const refused: string[] = []
  for (const [key, promise] of [...answers].sort(([first], [second]) => first < second ? -1 : 1)) {
    const { status, text, type } = await promise
    if (status !== 200) { refused.push(`${status} ${key}`); continue }
    const name = `${createHash('sha256').update(text).digest('hex').slice(0, 16)}.${type.includes('csv') ? 'csv' : 'json'}`
    writeFileSync(folder + name, text)
    index.answers[key] = name
  }
  writeFileSync(folder + searchFile, JSON.stringify(search))
  writeFileSync(`${folder}index.json`, JSON.stringify(index))
  mkdirSync(dirname(routesFile), { recursive: true })
  writeFileSync(routesFile, JSON.stringify([...crawler.seen].sort()))
  console.log(`${crawler.seen.size} pages, ${Object.keys(index.answers).length} answers in ${new Set(Object.values(index.answers)).size} files`)
  if (refused.length) console.log(`Refused by the backend, so not prepared:\n${refused.join('\n')}`)
})
