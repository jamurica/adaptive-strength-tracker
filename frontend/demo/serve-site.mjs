import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { extname, normalize, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { gzipSync } from 'node:zlib'
import { onParentExit } from '../e2e/parent-exit.mjs'

// Serves dist-demo as GitHub Pages does: in a folder named after the repository, compressed, files only.
const root = fileURLToPath(new URL('../dist-demo/', import.meta.url))
const folder = '/adaptive-strength-tracker/'
const types = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.csv': 'text/csv; charset=utf-8', '.svg': 'image/svg+xml',
}

const server = createServer(async (request, response) => {
  const { pathname } = new URL(request.url, 'http://localhost')
  const name = normalize(decodeURIComponent(pathname.slice(folder.length)) || 'index.html')
  try {
    if (!pathname.startsWith(folder) || name.startsWith('..') || name.startsWith(sep)) throw new Error('outside')
    const content = gzipSync(await readFile(root + name))
    response.writeHead(200, {
      'Content-Type': types[extname(name)] ?? 'application/octet-stream', 'Content-Encoding': 'gzip',
      'Content-Length': content.length, 'Cache-Control': 'max-age=600',
    })
    response.end(content)
  } catch {
    response.writeHead(404, { 'Content-Type': 'text/plain' })
    response.end('Not found')
  }
})
server.listen(Number(process.env.AST_DEMO_SITE_PORT), '127.0.0.1')
onParentExit(() => server.close(() => process.exit(0)))
