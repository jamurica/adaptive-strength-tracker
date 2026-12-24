import { defineConfig, devices } from '@playwright/test'
import base from './playwright.config'

/**
 * README screenshots from the synthetic demo database: npm run screenshots. Not part of CI. It uses
 * the E2E servers and ports, but the API serves a fresh demo database (scripts/serve_demo.py).
 */
const [api, client] = base.webServer as { command: string }[]
const shared = { locale: 'en-US', timezoneId: 'UTC', channel: process.env.AST_E2E_BROWSER_CHANNEL || undefined }

// Spread rather than defineConfig(base, …), which would also start the servers of the base configuration.
export default defineConfig({
  ...base,
  testDir: './screenshots',
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], ...shared, viewport: { width: 1280, height: 860 } } },
    { name: 'mobile', use: { ...devices['Pixel 7'], ...shared, deviceScaleFactor: 2 } },
  ],
  webServer: [{ ...api, command: `${api.command} scripts/serve_demo.py` }, client],
})
