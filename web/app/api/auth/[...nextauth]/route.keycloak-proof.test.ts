/** @jest-environment node */

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R009
// Constitutional basis: C-023, C-059, C-063
// Real chain, no stand-ins for the web: the real route, the real NextAuth handler and the real Keycloak provider build
// the authorize request for a Founder's step-up, and a real Keycloak answers it. It runs only from
// scripts/keycloak_google_signin_proof.sh, which supplies the Keycloak address; everywhere else it is skipped.

jest.mock('@/lib/auth-abuse-limiter', () => ({ enforceAuthAbuse: jest.fn().mockResolvedValue(null) }));
// NextAuth reads cookies and headers from the Next request scope, which a test does not have.
let mockRequestCookies: Array<{ name: string; value: string }> = [];
jest.mock('next/headers', () => ({
  cookies: async () => ({ getAll: () => mockRequestCookies }),
  headers: async () => new Headers({ 'content-type': 'application/x-www-form-urlencoded' }),
}));
jest.mock('@/lib/journey-telemetry', () => ({
  withJourneyTrace: (_name: string, operation: () => unknown) => operation(),
}));
jest.mock('@/lib/web-session-store', () => ({
  createOidcTransaction: jest.fn(),
  consumeOidcTransaction: jest.fn(),
  loadSession: jest.fn(),
  createSession: jest.fn(),
  revokeSession: jest.fn(),
  acquireRefreshLease: jest.fn(),
  completeRefresh: jest.fn(),
}));

import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { encode } from 'next-auth/jwt';
import { NextRequest } from 'next/server';

const issuer = process.env.WAOOAW_KEYCLOAK_PROOF_ISSUER;
const realKeycloak = issuer ? describe : describe.skip;
const secret = 'keycloak-proof-session-secret-only';
const origin = 'http://localhost:3000';

type Route = typeof import('./route');

async function startStepUp(route: Route, idToken: string) {
  const nextauth = ['signin', 'keycloak'];
  mockRequestCookies = [];
  const csrfResponse = await route.GET(new NextRequest(`${origin}/api/auth/csrf`), {
    params: { nextauth: ['csrf'] },
  } as never);
  const { csrfToken } = (await csrfResponse.json()) as { csrfToken: string };
  const session = await encode({ token: { sub: 'proof-subject', idToken }, secret });
  const cookies = csrfResponse.headers.getSetCookie().map((cookie) => {
    const [name, ...value] = cookie.split(';')[0].split('=');
    return { name, value: decodeURIComponent(value.join('=')) };
  });
  cookies.push({ name: 'next-auth.session-token', value: session });
  mockRequestCookies = cookies;
  const cookieHeader = cookies.map(({ name, value }) => `${name}=${value}`).join('; ');
  const response = await route.POST(
    new NextRequest(`${origin}/api/auth/signin/keycloak?prompt=login&max_age=0&acr_values=2`, {
      method: 'POST',
      body: new URLSearchParams({ csrfToken, callbackUrl: '/admin/pricing', waooawIntent: 'LOGIN', json: 'true' }),
      headers: { 'content-type': 'application/x-www-form-urlencoded', cookie: cookieHeader },
    }),
    { params: { nextauth } } as never
  );
  expect(response.status).toBe(200);
  const { url } = (await response.json()) as { url: string };
  const authorize = new URL(url);
  const first = await fetch(authorize, { redirect: 'manual' });
  return {
    query: Object.fromEntries(authorize.searchParams),
    firstHop: { status: first.status, location: first.headers.get('location') ?? '' },
  };
}

realKeycloak('Founder step-up against a real Keycloak', () => {
  let route: Route;

  beforeAll(async () => {
    process.env.KEYCLOAK_ISSUER = issuer;
    process.env.NEXTAUTH_URL = origin;
    process.env.NEXTAUTH_SECRET = secret;
    process.env.WAOOAW_SERVER_SESSION_MODE = 'disabled';
    route = await import('./route');
  });

  it('builds the Google step-up for a Google session and keeps the existing one for a password session', async () => {
    const googleIdToken = process.env.WAOOAW_KEYCLOAK_PROOF_ID_TOKEN ?? '';
    expect(JSON.parse(Buffer.from(googleIdToken.split('.')[1], 'base64url').toString()).idp).toBe('google');
    const passwordIdToken = `h.${Buffer.from(JSON.stringify({ sub: 'password-user' })).toString('base64url')}.s`;

    const googleSession = await startStepUp(route, googleIdToken);
    const passwordSession = await startStepUp(route, passwordIdToken);

    expect(googleSession.query).toMatchObject({
      client_id: 'waooaw-web',
      kc_idp_hint: 'google',
      prompt: 'select_account login',
      max_age: '0',
    });
    expect(googleSession.query.acr_values).toBeUndefined();
    expect([302, 303]).toContain(googleSession.firstHop.status);
    expect(googleSession.firstHop.location).toContain('/realms/waooaw/broker/google/login');
    expect(passwordSession.query).toMatchObject({ prompt: 'login', max_age: '0', acr_values: '2' });
    expect(passwordSession.query.kc_idp_hint).toBeUndefined();

    const output = process.env.WAOOAW_KEYCLOAK_PROOF_OUT;
    if (output) {
      mkdirSync(dirname(output), { recursive: true });
      writeFileSync(output, JSON.stringify({ googleSession, passwordSession }));
    }
  });
});
