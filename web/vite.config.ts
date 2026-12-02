import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The dev server proxies API calls to the FastAPI app on :8000 (`uv run python -m analyst.api`).
const api = 'http://127.0.0.1:8000'
const routes = ['/ask', '/workflows', '/citations', '/companies', '/runs', '/admin', '/health', '/config']

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: Object.fromEntries(routes.map((r) => [r, api])) },
})
