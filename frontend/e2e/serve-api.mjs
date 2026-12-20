import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const root = new URL('../../', import.meta.url)
const virtualEnvPath = fileURLToPath(
  new URL(process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python', root),
)
const python = process.env.AST_E2E_PYTHON || (existsSync(virtualEnvPath) ? virtualEnvPath : 'python')
// The screenshot configuration passes scripts/serve_demo.py instead.
const script = process.argv[2] ?? 'tests/serve_e2e.py'
const server = spawn(python, [script], { cwd: root, stdio: 'inherit' })

server.on('error', (error) => {
  console.error(error.message)
  process.exitCode = 1
})
server.on('exit', (code) => {
  process.exitCode = code ?? 1
})
