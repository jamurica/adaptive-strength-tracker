import { defineConfig, devices } from '@playwright/test'

/**
 * The online demo (docs/plans/online-demo.md): `npm run demo` builds it, records its answers from the
 * backend and tests the finished files. AST_DEMO_URL tests a published demo instead, with the list of
 * pages of the last recording.
 */
process.env.AST_E2E_API_PORT ||= '8540'
process.env.AST_DEMO_SITE_PORT ||= '5540'
const { default: base } = await import('./playwright.config')
const [api] = base.webServer as { command: string }[]
const channel = process.env.AST_E2E_BROWSER_CHANNEL || undefined
const published = process.env.AST_DEMO_URL
const local = `http://127.0.0.1:${process.env.AST_DEMO_SITE_PORT}/adaptive-strength-tracker/`
const tests = { testMatch: 'demo.spec.ts', dependencies: published ? [] : ['record'] }

export default defineConfig({
  ...base,
  testDir: './demo',
  fullyParallel: true,
  workers: 3,
  use: { ...base.use, baseURL: published ?? local },
  projects: [
    // A trace would hold every step of the crawler, and take most of the time.
    { name: 'record', testMatch: 'record.spec.ts', use: { ...devices['Desktop Chrome'], channel, trace: 'off' } },
    { name: 'desktop', ...tests, use: { ...devices['Desktop Chrome'], channel } },
    { name: 'mobile', ...tests, use: { ...devices['Pixel 7'], channel } },
    { name: 'iphone', ...tests, use: { ...devices['iPhone 14'] } },
  ],
  webServer: published ? undefined : [
    { ...api, command: `${api.command} scripts/serve_online_demo.py`, timeout: 120_000 },
    { name: 'Demo site', command: 'node ./demo/serve-site.mjs', url: local, reuseExistingServer: false },
  ],
})
