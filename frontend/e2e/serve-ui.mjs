import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { onParentExit } from './parent-exit.mjs'

// Vite for the E2E tests and screenshots, stopped when Playwright is gone (see parent-exit.mjs).
const vite = fileURLToPath(new URL('../node_modules/vite/bin/vite.js', import.meta.url))
const server = spawn(process.execPath, [vite, ...process.argv.slice(2)], {
  stdio: ['ignore', 'inherit', 'inherit'],
})

server.on('error', (error) => {
  console.error(error.message)
  process.exit(1)
})
server.on('exit', (code) => {
  process.exit(code ?? 1)
})
onParentExit(() => server.kill())
