import { defineConfig, devices } from '@playwright/test';

const qaBaseUrl = process.env.QA_BASE_URL;

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 45_000,
  expect: { timeout: 8_000 },
  fullyParallel: false,
  reporter: [['list']],
  use: {
    baseURL: qaBaseUrl || 'http://127.0.0.1:5173',
    ignoreHTTPSErrors: Boolean(qaBaseUrl?.startsWith('https://')),
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  webServer: qaBaseUrl ? undefined : [
    {
      command: 'npm run dev -- --host 127.0.0.1',
      url: 'http://127.0.0.1:5173',
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: 'python -m uvicorn app.main:app --host 127.0.0.1 --port 8000',
      cwd: './backend',
      url: 'http://127.0.0.1:8000/api/health',
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: {
        DATABASE_URL: 'sqlite:///./qa-playwright.db',
        SECRET_KEY: 'playwright-test-secret-longer-than-thirty-two-characters',
        ADMIN_USERNAME: 'playwright-admin',
        ADMIN_PASSWORD: 'Playwright-Test-Password-123!',
        UPLOAD_DIR: './qa-playwright-uploads',
        ENVIRONMENT: 'test',
      },
    },
  ],
});
