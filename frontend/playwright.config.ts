import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: 'e2e',
  workers: 1,
  timeout: 120_000,
  reporter: 'list',
  use: {
    baseURL: process.env.SENTINEL_TEST_URL || 'http://127.0.0.1:8765',
    timezoneId: 'UTC',
    viewport: { width: 1440, height: 1000 },
  },
  projects: ['chromium', 'webkit', 'firefox'].map((name) => ({
    name,
    use: { browserName: name as 'chromium' | 'webkit' | 'firefox' },
  })),
})
