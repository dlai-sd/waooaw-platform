// Implements: UX-VOICE-01 through UX-VOICE-12
// Constitutional basis: C-001, C-023, C-042, C-059, C-063, C-071

import AxeBuilder from '@axe-core/playwright';
import { expect, test, type BrowserContext, type Page } from '@playwright/test';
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

async function installCaptureMock(page: Page) {
  await page.addInitScript(() => {
    class CaptureRecorder {
      static isTypeSupported() {
        return true;
      }
      state: RecordingState = 'inactive';
      mimeType = 'audio/webm';
      ondataavailable: ((event: { data: Blob }) => void) | null = null;
      onstop: (() => void) | null = null;
      start() {
        this.state = 'recording';
      }
      pause() {
        this.state = 'paused';
      }
      resume() {
        this.state = 'recording';
      }
      stop() {
        this.state = 'inactive';
        this.ondataavailable?.({ data: new Blob(['governed voice'], { type: this.mimeType }) });
        this.onstop?.();
      }
    }
    Object.defineProperty(window, 'MediaRecorder', { configurable: true, value: CaptureRecorder });
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: async () => ({ getTracks: () => [{ stop() {} }] }) },
    });
  });
}

async function openVoice(page: Page, relationshipId = 'relationship-voice') {
  await page.goto(`/relationships/${relationshipId}`);
  await expect(page.getByRole('button', { name: 'Speak your message' })).toBeVisible();
}

// Dictation: press the mic, speak, press stop; the words land in the text box and nothing is sent.
async function dictate(page: Page) {
  await page.getByRole('button', { name: 'Speak your message' }).click();
  await expect(page.getByRole('button', { name: 'Stop and write it as text' })).toBeVisible();
  await page.getByRole('button', { name: 'Stop and write it as text' }).click();
  await expect(page.getByLabel('Message your professional')).toHaveValue('Please review this governed voice draft.');
}

test.beforeEach(async ({ context, page }, testInfo) => {
  await context.clearCookies();
  await addSession(context, testInfo.project.name);
  await installCaptureMock(page);
});

test('UX-VOICE-02 UX-VOICE-03 UX-VOICE-10: dictation puts the words in the text box and sends nothing until send', async ({
  page,
}) => {
  const requests: string[] = [];
  const sends: string[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/voice/')) requests.push(request.url());
    if (request.method() === 'POST' && /\/api\/conversations\//.test(request.url())) sends.push(request.url());
  });
  await openVoice(page);
  await dictate(page);

  expect(sends).toEqual([]);
  expect(requests.length).toBeGreaterThanOrEqual(3);
  expect(requests.every((url) => new URL(url).origin === 'http://127.0.0.1:3000')).toBe(true);
  expect(requests.every((url) => !/professional-runtime|ai-runtime|provider|storage/i.test(url))).toBe(true);
  await expect(page.getByLabel('I agree to record and transcribe this draft.')).toHaveCount(0);
});

test('UX-VOICE-09 UX-VOICE-10: exact viewport composition is accessible and unobscured', async ({ page }, testInfo) => {
  test.skip(
    !['chromium-expanded', 'chromium-compact-360', 'chromium-intermediate'].includes(testInfo.project.name),
    'Exact viewport matrix runs in Chromium.'
  );
  await openVoice(page);
  const mic = page.getByRole('button', { name: 'Speak your message' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(
    true
  );
  const geometry = await mic.evaluate((element) => {
    const bounds = element.getBoundingClientRect();
    return { left: bounds.left, right: bounds.right, width: bounds.width, viewport: innerWidth };
  });
  expect(geometry.left).toBeGreaterThanOrEqual(0);
  expect(geometry.right).toBeLessThanOrEqual(geometry.viewport);
  expect(geometry.width).toBeGreaterThanOrEqual(44);
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.filter(({ impact }) => impact === 'critical' || impact === 'serious')).toEqual([]);
  await page.getByLabel('Message your professional').focus();
  await page.keyboard.type('Typed without voice');
  await expect(page.getByLabel('Message your professional')).toHaveValue('Typed without voice');
});

test('UX-VOICE-06 UX-VOICE-12: offline and Emergency Stop fail closed with text fallback', async ({
  context,
  page,
}) => {
  await openVoice(page, 'relationship-voice-resilience');
  await page.getByRole('button', { name: 'Speak your message' }).click();
  await context.setOffline(true);
  await page.getByRole('button', { name: 'Stop and write it as text' }).click();
  await expect(page.getByRole('alert').filter({ hasText: /offline/i })).toBeVisible();
  await context.setOffline(false);
  await page.getByLabel('Message your professional').fill('Preserve this text fallback.');
  await page.getByRole('button', { name: 'Stop all agent work now' }).click();
  await expect(page.getByText(/Emergency Stop is active, so voice is off/)).toBeVisible();
  await expect(page.getByLabel('Message your professional')).toHaveValue('Preserve this text fallback.');
  await expect(page.getByLabel('Message your professional')).toBeDisabled();
  await expect(page.getByRole('button', { name: 'Send', exact: true })).toBeDisabled();
  await expect(page.getByRole('button', { name: 'Speak your message' })).toBeDisabled();
});

test('UX-VOICE-11: RTL, reduced motion, and 200 percent zoom preserve operation', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'chromium-expanded', 'Presentation variants run once in Chromium.');
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.setViewportSize({ width: 720, height: 450 });
  await openVoice(page, 'relationship-voice-presentation');
  await page.evaluate(() => {
    document.documentElement.dir = 'rtl';
  });
  await expect(page.getByRole('button', { name: 'Speak your message' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Stop all agent work now' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(
    true
  );
  await page.getByLabel('Message your professional').focus();
  await expect(page.getByLabel('Message your professional')).toBeFocused();
});
