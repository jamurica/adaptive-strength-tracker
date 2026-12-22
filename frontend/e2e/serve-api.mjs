import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { onParentExit } from './parent-exit.mjs'

const root = new URL('../../', import.meta.url)
const virtualEnvPath = fileURLToPath(
  new URL(process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python', root),
)
const python = process.env.AST_E2E_PYTHON || (existsSync(virtualEnvPath) ? virtualEnvPath : 'python')
// The screenshot configuration passes scripts/serve_demo.py instead.
const script = process.argv[2] ?? 'tests/serve_e2e.py'
// The server stops when its input pipe ends, so it never outlives this process (scripts/server_lifecycle.py).
const server = spawn(python, [script], {
  cwd: root,
  stdio: ['pipe', 'inherit', 'inherit'],
  env: { ...process.env, AST_EXIT_ON_STDIN_EOF: '1' },
})

server.on('error', (error) => {
  console.error(error.message)
  process.exit(1)
})
server.on('exit', (code) => {
  process.exit(code ?? 1)
})
server.stdin.on('error', () => {})

// Ending the server's input lets it shut down and remove its temporary folder. A kill is the fallback.
onParentExit(() => {
  server.stdin.end()
  setTimeout(() => server.kill(), 15000).unref()
})
