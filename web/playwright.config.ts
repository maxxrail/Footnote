import { defineConfig, devices } from '@playwright/test'

// Runs against an app that is already up (the Docker image in CI, or `python -m analyst.api`
// locally): E2E_BASE_URL, default http://localhost:8000. E2E_API_KEY is sent if the app needs one.
export default defineConfig({
  testDir: './e2e',
  timeout: 240_000,
  retries: 0,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'playwright-report' }]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:8000',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    viewport: { width: 1360, height: 860 },
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1360, height: 860 } } }],
})
