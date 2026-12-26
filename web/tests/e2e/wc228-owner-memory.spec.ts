// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6 browser acceptance of the owner-memory page)
// Constitutional basis: C-001, C-023, C-059, C-063

import AxeBuilder from '@axe-core/playwright';
import { expect, test, type BrowserContext } from '@playwright/test';
import { encode } from 'next-auth/jwt';

const secret = 'playwright-only-not-a-runtime-secret';

async function addSession(context: BrowserContext, projectName: string) {
  const value = await encode({
    secret,
    maxAge: 3600,
    token: {
      accessToken: `fixture-access-token-${projectName}`,
      accessTokenExpiresAt: Math.floor(Date.now() / 1000) + 3600,
      founder: false,
      sub: `fixture-user-${projectName}`,
    },
  });
  await context.addCookies([
    { name: 'next-auth.session-token', value, domain: '127.0.0.1', httpOnly: true, path: '/', sameSite: 'Lax' },
  ]);
}

test.beforeEach(async ({ context }, testInfo) => {
  await context.clearCookies();
  await addSession(context, testInfo.project.name);
});

test('the owner reaches the memory page from the workspace, corrects an item and then forgets it', async ({
  page,
}, testInfo) => {
  test.skip(testInfo.project.name !== 'chromium-expanded', 'One desktop run of the owner-memory journey.');
  await page.goto('/relationships/relationship-active');
  await page.getByRole('link', { name: 'What I remember from you' }).click();
  await expect(page).toHaveURL(/\/relationships\/relationship-active\/memory$/);
  await expect(page.getByRole('heading', { name: 'What your agent remembers from you' })).toBeVisible();
  await expect(page.getByText('never discount the signature thali')).toBeVisible();

  await page.getByRole('button', { name: 'Correct' }).click();
  await page.getByLabel('What it should say').fill('avoid weekday discounts on the signature thali');
  await page.getByRole('button', { name: 'Save correction' }).click();
  await expect(page.getByText('avoid weekday discounts on the signature thali')).toBeVisible();
  await page.getByText('What you said before').click();
  await expect(page.getByText('never discount the signature thali')).toBeVisible();

  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.filter(({ impact }) => impact === 'critical' || impact === 'serious')).toEqual([]);

  await page.getByRole('button', { name: 'Forget' }).click();
  await expect(page.getByText('Forgotten. Not used any more.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Correct' })).toHaveCount(0);
  await page.reload();
  await expect(page.getByText('Forgotten. Not used any more.')).toBeVisible();
});
