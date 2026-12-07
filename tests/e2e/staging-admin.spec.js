import { readFile } from 'node:fs/promises';
import process from 'node:process';
import { test, expect } from '@playwright/test';

test('isolated staging admin can log in and open dashboard', async ({ page }) => {
  test.skip(!process.env.QA_BASE_URL || !process.env.QA_CREDENTIALS_FILE, 'Requires a running isolated QA staging session.');
  const credentials = JSON.parse(await readFile(process.env.QA_CREDENTIALS_FILE, 'utf8'));
  await page.goto('/admin/login', { waitUntil: 'domcontentloaded' });
  await page.getByLabel(/username/i).fill(credentials.username);
  await page.getByLabel(/password/i).fill(credentials.password);
  await page.getByRole('button', { name: /sign in/i }).click();
  await expect(page).toHaveURL(/\/admin\/?$/);
  await expect(page.locator('main h1')).toBeVisible();
});
