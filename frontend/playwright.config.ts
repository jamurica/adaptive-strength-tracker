import { randomUUID } from 'node:crypto'
import { defineConfig, devices } from '@playwright/test'
import { RUN_ID_VARIABLE } from './e2e/server-folders'

// Set both ports to run several suites at the same time, each with its own servers, database and Vite cache.
const clientPort = Number(process.env.AST_E2E_CLIENT_PORT || 5517)
const apiPort = Number(process.env.AST_E2E_API_PORT || 8510)
const viteCache = process.env.AST_E2E_CLIENT_PORT ? `node_modules/.vite-e2e-${clientPort}` : ''
const clientOrigin = `http://127.0.0.1:${clientPort}`
const apiOrigin = `http://127.0.0.1:${apiPort}`
// An installed Chrome or Edge replaces the Chromium of Playwright. WebKit has no such choice.
const channel = process.env.AST_E2E_BROWSER_CHANNEL || undefined
// Marks this run's server folders, so that the run removes them after its servers stop (e2e/global-setup.ts).
// Workers load this file again and inherit the value.
const runId = (process.env[RUN_ID_VARIABLE] ||= randomUUID())

export default defineConfig({
  testDir: './e2e',
  globalSetup: './e2e/global-setup.ts',
  forbidOnly: Boolean(process.env.CI),
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  // The annotations of GitHub name the failed test and its error, also for a reader without a sign-in.
  reporter: process.env.CI ? [['list'], ['github']] : 'list',
  use: {
    baseURL: clientOrigin,
    actionTimeout: 8000,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], channel } },
    { name: 'mobile', use: { ...devices['Pixel 7'], channel } },
    // The iPhone is the main phone (DECISIONS 076): WebKit, the engine of Safari, in the size of an iPhone.
    // Safari on a real phone is tried in V0.6c.
    { name: 'iphone', use: { ...devices['iPhone 14'] } },
  ],
  webServer: [
    {
      name: 'Test API',
      command: 'node ./e2e/serve-api.mjs',
      url: `${apiOrigin}/api/v1/health`,
      reuseExistingServer: false,
      gracefulShutdown: { signal: 'SIGTERM', timeout: 5000 },
      env: {
        AST_E2E_API_PORT: String(apiPort),
        AST_FRONTEND_ORIGINS: JSON.stringify([clientOrigin]),
        [RUN_ID_VARIABLE]: runId,
      },
    },
    {
      name: 'Test UI',
      command: `node ./e2e/serve-ui.mjs --port ${clientPort}`,
      url: clientOrigin,
      reuseExistingServer: false,
      env: { VITE_API_PROXY_TARGET: apiOrigin, AST_VITE_CACHE_DIR: viteCache },
    },
  ],
})
