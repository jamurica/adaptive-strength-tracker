import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

const root = fileURLToPath(new URL('../', import.meta.url))

export default defineConfig(({ mode }) => {
  const { VITE_API_PROXY_TARGET = 'http://127.0.0.1:8000' } = loadEnv(mode, root)
  const proxy = { '/api': { target: VITE_API_PROXY_TARGET, changeOrigin: true } }
  const server = { host: '127.0.0.1', port: 5173, strictPort: true, proxy }
  return { plugins: [react(), tailwindcss()], server, preview: server }
})
