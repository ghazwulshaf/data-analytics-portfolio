import AxeBuilder from '@axe-core/playwright';
import process from 'node:process';
import { test, expect } from '@playwright/test';

const routes = [
  ['/id/', 'id'],
  ['/id/about', 'id'],
  ['/id/portfolio', 'id'],
  ['/id/projects', 'id'],
  ['/id/contact', 'id'],
  ['/id/portfolio/sales-performance', 'id'],
  ['/en/', 'en'],
  ['/en/about', 'en'],
  ['/en/portfolio', 'en'],
  ['/en/projects', 'en'],
  ['/en/contact', 'en'],
  ['/en/portfolio/sales-performance', 'en'],
  ['/id/not-a-real-page-for-qa', 'id'],
  ['/admin/login', null],
];

function syntheticSite(portfolios = []) {
  return {
    language: 'id',
    profile: { name: 'QA Analyst', intro: 'Synthetic QA profile.', location: 'Jakarta', role: 'Data Analyst' },
    portfolios, projects: [], skills: [], experiences: [], settings: {},
    pages: [
      { slug: 'home', title: 'Home', subtitle: '', body: '' },
      { slug: 'about', title: 'Tentang Saya', subtitle: '', body: '' },
      { slug: 'portfolio', title: 'Portfolio', subtitle: '', body: '' },
      { slug: 'projects', title: 'Projects', subtitle: '', body: '' },
      { slug: 'contact', title: 'Kontak', subtitle: '', body: '' },
    ],
  };
}

test('public routes render without runtime errors, overflow, or WCAG A/AA axe violations', async ({ page }) => {
  test.setTimeout(120_000);
  await page.route('**/api/public/site**', route => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify(syntheticSite([
      { id: 'qa-sales', slug: 'sales-performance', title: 'Sales Performance Analysis', category: 'Power BI', year: '2026', type: 'Business Intelligence', summary: 'Synthetic QA portfolio item.', tools: ['Power BI'], tone: 'blue' },
    ])),
  }));
  const runtimeErrors = [];
  const externalFontRequests = [];
  page.on('pageerror', error => runtimeErrors.push(error.message));
  page.on('request', request => {
    if (/fonts\.(googleapis|gstatic)\.com/.test(request.url())) externalFontRequests.push(request.url());
  });

  for (const [route, language] of routes) {
    await page.setViewportSize({ width: 1365, height: 900 });
    await page.goto(route, { waitUntil: 'domcontentloaded' });
    await expect(page.locator('h1')).toHaveCount(1);
    if (language) await expect(page.locator('html')).toHaveAttribute('lang', language);
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => getComputedStyle(document.documentElement).fontFamily)).toContain('DM Sans');

    const desktopAudit = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(desktopAudit.violations, `${route} desktop axe violations: ${JSON.stringify(desktopAudit.violations.map(item => ({ id: item.id, nodes: item.nodes.map(node => ({ target: node.target, summary: node.failureSummary })) })))}`).toEqual([]);

    await page.setViewportSize({ width: 320, height: 740 });
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(overflow, `${route} mobile horizontal overflow`).toBe(false);
    const mobileAudit = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(mobileAudit.violations, `${route} mobile axe violations: ${JSON.stringify(mobileAudit.violations.map(item => ({ id: item.id, nodes: item.nodes.map(node => ({ target: node.target, summary: node.failureSummary })) })))}`).toEqual([]);
  }
  expect(runtimeErrors).toEqual([]);
  expect(externalFontRequests).toEqual([]);
});

test('portfolio search, filter, navigation, and mobile menu work', async ({ page }) => {
  // A clean staging database deliberately keeps sample content unpublished.
  // Provide a deterministic public payload so this exercises the real UI interaction.
  await page.route('**/api/public/site**', route => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify(syntheticSite([
      { id: 'qa-sales', slug: 'qa-sales', title: 'Sales Performance Analysis', category: 'Power BI', year: '2026', type: 'Business Intelligence', summary: 'Synthetic QA portfolio item.', tools: ['Power BI'], tone: 'blue' },
      { id: 'qa-excel', slug: 'qa-excel', title: 'Excel Reporting Automation', category: 'Excel', year: '2025', type: 'Spreadsheet Engineering', summary: 'Synthetic QA portfolio item.', tools: ['Excel'], tone: 'green' },
      { id: 'qa-tableau', slug: 'qa-tableau', title: 'Customer Insight Explorer', category: 'Tableau', year: '2024', type: 'Exploratory Analysis', summary: 'Synthetic QA portfolio item.', tools: ['Tableau'], tone: 'orange' },
    ])),
  }));
  await page.goto('/id/portfolio', { waitUntil: 'domcontentloaded' });
  await expect(page.locator('.project-card')).toHaveCount(3);
  const search = page.getByRole('searchbox');
  await search.fill('Power BI');
  await expect(page.locator('.project-card')).toHaveCount(1);
  await expect(page.locator('.project-card h3')).toContainText('Sales Performance');

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/id/');
  const menu = page.locator('button[aria-expanded]').first();
  if (await menu.count()) {
    await menu.click();
    await expect(menu).toHaveAttribute('aria-expanded', 'true');
  }
});

test('contact form validation and skip-link keyboard focus work', async ({ page }) => {
  test.skip(test.info().project.name === 'webkit' && process.platform === 'win32', 'Windows Playwright WebKit does not focus links with keyboard Tab; this case runs in the Linux WebKitGTK environment.');
  await page.route('**/api/public/site**', route => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({ language: 'id', profile: {}, portfolios: [], projects: [], skills: [], experiences: [], pages: [{ slug: 'contact', title: 'Kontak', subtitle: 'Hubungi saya.', body: 'Kirim pesan melalui formulir kontak.' }], settings: {} }),
  }));
  await page.goto('/id/contact', { waitUntil: 'domcontentloaded' });
  await page.keyboard.press('Tab');
  await expect(page.locator('.skip-link')).toBeFocused();
  const form = page.locator('form').first();
  await expect.poll(() => form.evaluate(element => element.checkValidity())).toBe(false);
});

test('site load error is announced and retry recovers', async ({ page }) => {
  let allowRetry = false;
  await page.route('**/api/public/site**', async route => {
    if (!allowRetry) {
      await route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ detail: 'Synthetic QA outage' }) });
      return;
    }
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(syntheticSite()) });
  });
  await page.goto('/id/', { waitUntil: 'domcontentloaded' });
  await expect(page.getByRole('alert')).toBeVisible();
  allowRetry = true;
  await page.getByRole('button', { name: /coba lagi/i }).evaluate(button => button.click());
  await expect(page.getByRole('alert')).toHaveCount(0);
  await expect(page.locator('h1')).toHaveCount(1);
});

test('responsive layout has no horizontal overflow across common viewport widths', async ({ page }) => {
  test.setTimeout(120_000);
  const widths = [320, 360, 390, 768, 1024, 1365, 1920];
  const responsiveRoutes = ['/id/', '/id/portfolio', '/id/projects', '/id/contact', '/id/portfolio/sales-performance', '/admin/login'];
  for (const route of responsiveRoutes) {
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(route, { waitUntil: 'domcontentloaded' });
      await expect(page.locator('h1')).toHaveCount(1);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
      expect(overflow, `${route} at ${width}px`).toBe(false);
    }
  }
});
