import { spawn, spawnSync } from 'node:child_process'
import type { ChildProcess } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { createServer } from 'node:net'
import type { AddressInfo } from 'node:net'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

/**
 * The built page and the API from one server in hosted mode (tests/serve_hosted.py). The browser
 * opens a public address, and its requests are forwarded to the server on this computer, so the
 * browser enforces the real security headers without a certificate.
 */
const site = 'https://ast.example.com'
const frontend = fileURLToPath(new URL('../', import.meta.url))
let server: ChildProcess | undefined
let folder = ''
let target = ''

test.skip(({ isMobile }) => isMobile, 'The server does not depend on the size of the screen.')

function freePort(): Promise<number> {
  return new Promise((resolve, reject) => {
    const probe = createServer()
    probe.on('error', reject)
    probe.listen(0, '127.0.0.1', () => {
      const { port } = probe.address() as AddressInfo
      probe.close(() => resolve(port))
    })
  })
}

test.beforeAll(async () => {
  test.setTimeout(90_000)
  folder = mkdtempSync(join(tmpdir(), 'ast-page-'))
  const vite = join(frontend, 'node_modules', 'vite', 'bin', 'vite.js')
  const build = spawnSync(process.execPath, [vite, 'build', '--outDir', folder, '--emptyOutDir', '--logLevel', 'error'], {
    cwd: frontend, encoding: 'utf8',
  })
  expect(build.status, build.stderr).toBe(0)
  const port = await freePort()
  target = `http://127.0.0.1:${port}`
  server = spawn(process.execPath, ['./e2e/serve-api.mjs', 'tests/serve_hosted.py'], {
    // An open input pipe: the server stops when it ends (parent-exit.mjs).
    cwd: frontend, stdio: ['pipe', 'inherit', 'inherit'],
    env: { ...process.env, AST_E2E_API_PORT: String(port), AST_E2E_PUBLIC_URL: site, AST_E2E_STATIC_DIR: folder },
  })
  // Any answer means that it listens; the own host name is checked by the server.
  await expect.poll(async () => fetch(`${target}/api/v1/health`).then((answer) => answer.status, () => 0), { timeout: 40_000 }).toBe(400)
})

test.afterAll(async () => {
  if (server && server.exitCode === null) {
    const stopped = new Promise((resolve) => server!.once('exit', resolve))
    server.kill()
    await stopped
  }
  if (folder) rmSync(folder, { recursive: true, force: true })
})

/** Forwards the public address, and collects what the browser blocked or reported. */
async function openSite(page: Page) {
  const problems: string[] = []
  page.on('console', (message) => { if (message.type() === 'error') problems.push(message.text()) })
  page.on('pageerror', (error) => problems.push(error.message))
  await page.addInitScript(() => {
    document.addEventListener('securitypolicyviolation', (event) => console.error(`Blocked: ${event.violatedDirective} ${event.blockedURI}`))
  })
  await page.route(`${site}/**`, async (route) => {
    const request = route.request()
    const headers: Record<string, string> = { ...await request.allHeaders(), host: new URL(site).host }
    // The browser adds this header after the request was intercepted.
    if (request.method() !== 'GET') headers.origin ??= site
    await route.fulfill({ response: await route.fetch({ url: request.url().replace(site, target), headers }) })
  })
  await page.goto(`${site}/`)
  return problems
}

test('the built page works under the content policy of hosted mode', async ({ page }) => {
  test.setTimeout(90_000)
  const problems = await openSite(page)
  await expect(page.getByRole('heading', { name: 'Dashboard', level: 1 })).toBeVisible()

  // Enough synthetic history for every chart.
  const bench = await page.evaluate(async () => {
    const exercises = await (await fetch('/api/v1/exercises?limit=200')).json() as { id: string; canonical_name: string }[]
    const id = exercises.find((item) => item.canonical_name === 'Barbell Bench Press')!.id
    for (let index = 0; index < 5; index += 1) {
      const day = new Date(Date.now() - (30 - index * 6) * 86_400_000).toISOString().slice(0, 10)
      const answer = await fetch('/api/v1/workouts', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: `Synthetic hosted day ${index}`, performed_on: day, status: 'completed',
          exercises: [{
            exercise_id: id, loading_convention: 'total', execution: 'bilateral',
            sets: [0, 1, 2].map(() => ({ set_type: 'working', status: 'completed', weight_kg: 60 + index * 2.5, repetitions: 8, rir: 2 })),
          }],
        }),
      })
      if (answer.status !== 201) throw new Error(await answer.text())
    }
    return id
  })

  const pages: [string, string][] = [
    ['#/history', '.history-row'], ['#/next-workout', '[aria-label="Proposed exercises"]'], ['#/progression', '.target-section'],
    [`#/exercises/${bench}/progress`, '.recharts-line'], [`#/exercises/${bench}/records`, '.records-group'],
    ['#/analytics/volume', '.recharts-bar'], ['#/analytics/map', '[aria-label="Body regions, front view"]'],
    ['#/analytics/compare', '.records-group'], ['#/goals', 'h1'], ['#/exercises', '[type=search]'], ['#/equipment', 'h1'],
    ['#/body', 'h1'], ['#/administration', '[type=search]'], ['#/history/notebook', 'textarea'], ['#/workouts/new', '[type=search]'],
    ['#/train', '.train-starts'],
  ]
  for (const [address, content] of pages) {
    await page.evaluate((to) => { window.location.hash = to }, address)
    await expect(page.locator(content).first(), address).toBeVisible()
    await expect(page.locator('.loading'), address).toHaveCount(0)
  }

  // A download goes around the forwarding of this test, so the link is read instead of clicked.
  await page.evaluate(() => { window.location.hash = '#/history' })
  const address = await page.getByRole('link', { name: 'Export CSV' }).evaluate((link) => (link as HTMLAnchorElement).href)
  expect(new URL(address).origin).toBe(site)
  const csv = await page.evaluate(async (url) => (await fetch(url)).text(), address)
  expect(csv).toContain('Synthetic hosted day 4')
  expect(problems).toEqual([])
})

test('a script that does not belong to the page is blocked', async ({ page }) => {
  const problems = await openSite(page)
  await expect(page.getByRole('heading', { name: 'Dashboard', level: 1 })).toBeVisible()
  const ran = await page.evaluate(async () => {
    const inline = document.createElement('script')
    inline.textContent = 'window.foreign = true'
    const remote = document.createElement('script')
    remote.src = 'https://evil.example.com/script.js'
    const done = new Promise((resolve) => { remote.onerror = resolve; remote.onload = resolve })
    document.body.append(inline, remote)
    await done
    return 'foreign' in window
  })
  expect(ran).toBe(false)
  expect(problems.filter((text) => text.startsWith('Blocked: script-src'))).toHaveLength(2)
})
