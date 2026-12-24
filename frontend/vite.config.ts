import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

const root = fileURLToPath(new URL('../', import.meta.url))

export default defineConfig(({ mode }) => {
  const { VITE_API_PROXY_TARGET = 'http://127.0.0.1:8000' } = loadEnv(mode, root)
  // The API has no sign-in in local mode. With xfwd it learns who really asks, and refuses another computer.
  const proxy = { '/api': { target: VITE_API_PROXY_TARGET, changeOrigin: true, xfwd: true } }
  const server = { host: '127.0.0.1', port: 5173, strictPort: true, proxy }
  // Unset by default. E2E runs on their own port set it, because Vite servers cannot share a cache.
  const cacheDir = process.env.AST_VITE_CACHE_DIR || undefined
  return { plugins: [react(), tailwindcss()], cacheDir, server, preview: server }
})
