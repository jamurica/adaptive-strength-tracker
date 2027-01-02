import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'
import type { Plugin } from 'vite'

const root = fileURLToPath(new URL('../', import.meta.url))

/** The online demo starts from its own file (docs/plans/online-demo.md). An ordinary build never names it. */
const demoPage: Plugin = {
  name: 'ast-online-demo',
  transformIndexHtml: {
    order: 'pre',
    handler: (html) => ({
      html: html
        .replace('/src/main.tsx', '/src/demo/main.tsx')
        .replace('<title>', '<title>Demo · ')
        .replace('<div id="root"></div>', `<div id="root"><p class="demo-wait">Loading the demo…</p></div>
    <noscript>The demo needs JavaScript. AST itself is on <a href="https://github.com/jamurica/adaptive-strength-tracker">GitHub</a>.</noscript>`),
      tags: [
        // The browser refuses any request to another address.
        { tag: 'meta', attrs: { 'http-equiv': 'Content-Security-Policy', content: "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'none'" }, injectTo: 'head-prepend' },
        { tag: 'link', attrs: { rel: 'preload', as: 'fetch', crossorigin: '', href: './demo/index.json' } },
      ],
    }),
  },
}

export default defineConfig(({ mode }) => {
  const { VITE_API_PROXY_TARGET = 'http://127.0.0.1:8000' } = loadEnv(mode, root)
  // The API has no sign-in in local mode. With xfwd it learns who really asks, and refuses another computer.
  const proxy = { '/api': { target: VITE_API_PROXY_TARGET, changeOrigin: true, xfwd: true } }
  const server = { host: '127.0.0.1', port: 5173, strictPort: true, proxy }
  // Unset by default. E2E runs on their own port set it, because Vite servers cannot share a cache.
  const cacheDir = process.env.AST_VITE_CACHE_DIR || undefined
  // Relative addresses, because the demo is published in a folder of the site.
  const demo = mode === 'demo' && { base: './', build: { outDir: 'dist-demo', chunkSizeWarningLimit: 550 } }
  return { ...demo, plugins: [react(), tailwindcss(), demo && demoPage], cacheDir, server, preview: server }
})
