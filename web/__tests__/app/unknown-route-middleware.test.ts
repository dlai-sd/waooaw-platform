/** @jest-environment node */

// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004
// Constitutional basis: C-059, C-063, C-101

import { NextRequest } from 'next/server';
import { getMessages } from '@/lib/i18n';
import middleware from '../../middleware';

const visit = (path: string, cookie?: string) =>
  middleware(new NextRequest(`https://app.example${path}`, cookie ? { headers: { cookie } } : undefined));

describe('an address that is no page of ours answers a real 404 (WC222-R004)', () => {
  beforeEach(() => {
    process.env.WAOOAW_SERVER_SESSION_MODE = 'enforced';
  });
  afterEach(() => {
    Reflect.deleteProperty(process.env, 'WAOOAW_SERVER_SESSION_MODE');
  });

  it('says 404 in plain text with the application’s own words, keeps it out of search and sets the policy', async () => {
    const response = await visit('/no-such-page');

    expect(response.status).toBe(404);
    expect(response.headers.get('content-type')).toBe('text/plain; charset=utf-8');
    expect(response.headers.get('x-robots-tag')).toBe('noindex, nofollow');
    expect(response.headers.get('content-security-policy')).toContain("default-src 'self'");
    const words = getMessages('en');
    expect(await response.text()).toBe(`${words.pageNotFound}\n${words.pageNotFoundDescription}`);
  });

  it('answers in the owner’s language', async () => {
    const response = await visit('/no-such-page', 'waooaw-locale=hi');

    expect(response.status).toBe(404);
    expect(await response.text()).toContain(getMessages('hi').pageNotFound);
  });

  it('refuses an unknown page inside a protected family and a deep unknown address, signed in or not', async () => {
    for (const path of [
      '/settings/nope',
      '/marketplace/a/b',
      '/admin/unknown',
      '/relationships/x/y/z',
      '/founder/nope',
    ])
      expect((await visit(path)).status).toBe(404);
    expect((await visit('/alerts/nope', '__Host-waooaw-session=session')).status).toBe(404);
  });

  it.each([
    '/',
    '/about',
    '/login',
    '/marketplace/some-agent',
    '/blogs',
    '/professionals/mine/selection',
    '/employment-contract',
  ])('lets the known page %s through', async (path) => {
    const response = await visit(path, '__Host-waooaw-session=session');

    expect(response.status).toBe(200);
    expect(response.headers.get('x-middleware-next')).toBe('1');
  });

  it('sends a signed-out visit to a known protected page to sign in, as before', async () => {
    const response = await visit('/settings');

    expect(response.status).toBe(307);
    expect(response.headers.get('location')).toBe('https://app.example/login?returnTo=%2Fsettings');
  });

  it.each([
    '/favicon.ico',
    '/robots.txt',
    '/sitemap.xml',
    '/manifest.webmanifest',
    '/waooaw-platform-logo.png',
    '/landing/hero-1-448.webp',
    '/_next/static/chunks/main.js',
    '/api/health/live',
  ])('lets the static or framework address %s through', async (path) => {
    const response = await visit(path);

    expect(response.status).toBe(200);
    expect(response.headers.get('x-middleware-next')).toBe('1');
  });
});
