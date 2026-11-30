/** @jest-environment node */

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012, WC186-R015
// Constitutional basis: C-023, C-059, C-063, C-088

import { NextRequest } from 'next/server';
import { accessTokenFromRequest } from '@/lib/server-auth';

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn(), getServerAccessToken: jest.fn() }));
jest.mock('@/lib/platform-access-server', () => ({
  // Stands in for the Business Platform: it reports whatever role the test token carries.
  resolvePlatformAccess: jest.fn(async (accessToken?: string) => {
    const roles: string[] = accessToken
      ? (JSON.parse(Buffer.from(accessToken.split('.')[1] ?? '', 'base64url').toString() || '{}').realm_access?.roles ??
        [])
      : [];
    return {
      founder: roles.includes('founder'),
      administrator: roles.includes('founder') || roles.includes('pricing_admin'),
    };
  }),
}));

const id = '7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11';
const key = '11111111-1111-4111-8111-111111111111';

function token(claims: Record<string, unknown>): string {
  return `e30.${Buffer.from(JSON.stringify(claims)).toString('base64url')}.sig`;
}

const founder = token({ sub: 'founder-1', realm_access: { roles: ['founder'] } });
const admin = token({ sub: 'admin-1', realm_access: { roles: ['pricing_admin'] } });
const customer = token({ sub: 'customer-1', realm_access: { roles: ['employer'] } });

const context = (path?: string[]) => ({ params: Promise.resolve({ path }) });
const get = (path: string) => new NextRequest(`http://localhost/api/admin/founder/${path}`, { method: 'GET' });
const post = (path: string, body: string, headers: Record<string, string> = {}) =>
  new NextRequest(`http://localhost/api/admin/founder/${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Origin: 'http://localhost', 'Idempotency-Key': key, ...headers },
    body,
  });
const upstream = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

describe('Founder screens proxy route', () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    jest.clearAllMocks();
    jest.mocked(accessTokenFromRequest).mockResolvedValue(founder);
  });

  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('requires a secure session', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue(undefined);
    const { GET } = await import('./route');

    expect((await GET(get('sales'), context(['sales']))).status).toBe(401);
  });

  it.each([
    ['a customer', customer],
    ['a pricing administrator without the Founder role', admin],
  ])('refuses %s on every money and sales route without calling the Business Platform', async (_who, who) => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue(who);
    global.fetch = jest.fn();
    const { GET, POST } = await import('./route');

    for (const path of ['sales', `sales/${id}`, 'money', 'money/tax-documents', 'money/discrepancies', 'alerts']) {
      const response = await GET(get(path), context(path.split('/')));
      expect(response.status).toBe(403);
      expect(await response.json()).toMatchObject({ code: 'FOUNDER_FORBIDDEN' });
    }
    const gate = await POST(post('money/gate', '{}'), context(['money', 'gate']));
    expect(gate.status).toBe(403);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('passes a read to the Business Platform with the caller token and the answer back', async () => {
    global.fetch = jest.fn().mockResolvedValue(upstream(200, { schemaVersion: '1.0', hires: [] }));
    const { GET } = await import('./route');

    const response = await GET(get('sales?limit=50'), context(['sales']));

    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ schemaVersion: '1.0', hires: [] });
    const [url, init] = jest.mocked(global.fetch).mock.calls[0];
    expect(String(url)).toBe('http://localhost:5001/api/v1/founder/sales?limit=50');
    expect((init?.headers as Record<string, string>).Authorization).toBe(`Bearer ${founder}`);
  });

  it('passes a step-up refusal from the Business Platform through unchanged so the page can ask for the sign-in', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue(upstream(403, { code: 'FOUNDER_STEP_UP_REQUIRED', detail: 'Sign in again.' }));
    const { POST } = await import('./route');

    const response = await POST(
      post('money/gate', JSON.stringify({ schemaVersion: '1.0', enabled: true, reason: 'Written decision' })),
      context(['money', 'gate'])
    );

    expect(response.status).toBe(403);
    expect(await response.json()).toMatchObject({ code: 'FOUNDER_STEP_UP_REQUIRED' });
  });

  it('needs an idempotency key and refuses an unknown route or method', async () => {
    global.fetch = jest.fn();
    const { GET, POST } = await import('./route');

    const noKey = new NextRequest('http://localhost/api/admin/founder/money/gate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: 'http://localhost' },
      body: '{}',
    });
    expect((await POST(noKey, context(['money', 'gate']))).status).toBe(400);
    expect((await GET(get('money/gate'), context(['money', 'gate']))).status).toBe(404);
    expect((await GET(get('pricing/drafts'), context(['pricing', 'drafts']))).status).toBe(404);
    expect((await POST(post('sales', '{}'), context(['sales']))).status).toBe(404);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('refuses a cross-origin write', async () => {
    global.fetch = jest.fn();
    const { POST } = await import('./route');

    const response = await POST(
      post('money/gate', '{}', { Origin: 'https://elsewhere.example' }),
      context(['money', 'gate'])
    );

    expect(response.status).toBe(403);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('only lets a resolve through for a real discrepancy id', async () => {
    global.fetch = jest.fn().mockResolvedValue(upstream(200, { resolved: true }));
    const { POST } = await import('./route');

    expect(
      (
        await POST(
          post(`money/discrepancies/${id}/resolve`, '{"schemaVersion":"1.0"}'),
          context(['money', 'discrepancies', id, 'resolve'])
        )
      ).status
    ).toBe(200);
    expect(
      (
        await POST(
          post('money/discrepancies/not-an-id/resolve', '{}'),
          context(['money', 'discrepancies', 'not-an-id', 'resolve'])
        )
      ).status
    ).toBe(404);
  });
});
