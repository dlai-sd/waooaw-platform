/** @jest-environment node */

// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R004
// Constitutional basis: C-026 (Tenant Isolation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { NextRequest } from 'next/server';
import { getPortalAppearance, identityProblem, replacePortalAppearance } from '@/lib/api/identity';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { GET, PUT } from './route';

jest.mock('@/lib/api/identity', () => ({
  getPortalAppearance: jest.fn(),
  identityProblem: jest.fn(),
  replacePortalAppearance: jest.fn(),
}));
jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));
jest.mock('@/lib/server-failure-boundary', () => ({
  readRequestJson: (request: Request) => request.json(),
  withServerFailureBoundary: (_event: string, handler: unknown) => handler,
}));

function request(method: 'GET' | 'PUT', body?: unknown, origin = 'https://waooaw.test') {
  return new NextRequest('https://waooaw.test/api/identity/appearance', {
    method,
    headers: { origin, 'content-type': 'application/json' },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
}

describe('appearance BFF', () => {
  const priorOrigin = process.env.NEXTAUTH_URL;
  beforeEach(() => {
    jest.clearAllMocks();
    process.env.NEXTAUTH_URL = 'https://waooaw.test';
    jest.mocked(accessTokenFromRequest).mockResolvedValue('synthetic-access-token');
    jest.mocked(getPortalAppearance).mockResolvedValue('skin=classic');
    jest.mocked(replacePortalAppearance).mockImplementation(async (_token, value) => value);
  });
  afterAll(() => {
    if (priorOrigin === undefined) Reflect.deleteProperty(process.env, 'NEXTAUTH_URL');
    else process.env.NEXTAUTH_URL = priorOrigin;
  });

  it('reads the saved appearance of the signed-in person', async () => {
    const response = await GET(request('GET'));
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ appearance: 'skin=classic' });
    expect(response.headers.get('cache-control')).toBe('no-store');
  });

  it('saves a valid appearance', async () => {
    const response = await PUT(request('PUT', { appearance: 'skin=sunrise&dock=bottom&welcomed=1' }));
    expect(response.status).toBe(200);
    expect(replacePortalAppearance).toHaveBeenCalledWith(
      'synthetic-access-token',
      'skin=sunrise&dock=bottom&welcomed=1'
    );
  });

  it.each([[{ appearance: 'skin=neon' }], [{ appearance: 'skin=classic;x' }], [{ appearance: 7 }], [{}], [null]])(
    'refuses %j and saves nothing',
    async (body) => {
      const response = await PUT(request('PUT', body));
      expect(response.status).toBe(400);
      expect(replacePortalAppearance).not.toHaveBeenCalled();
    }
  );

  it('refuses another origin and a missing session', async () => {
    expect((await PUT(request('PUT', { appearance: '' }, 'https://evil.test'))).status).toBe(403);
    jest.mocked(accessTokenFromRequest).mockResolvedValue(undefined as never);
    expect((await PUT(request('PUT', { appearance: '' }))).status).toBe(401);
    expect((await GET(request('GET'))).status).toBe(401);
    expect(replacePortalAppearance).not.toHaveBeenCalled();
  });

  it('passes the platform problem through, on read and on save', async () => {
    jest.mocked(identityProblem).mockResolvedValue({ status: 503, body: { code: 'X' } });
    jest.mocked(getPortalAppearance).mockRejectedValue(new Error('down'));
    jest.mocked(replacePortalAppearance).mockRejectedValue(new Error('down'));
    expect((await GET(request('GET'))).status).toBe(503);
    expect((await PUT(request('PUT', { appearance: '' }))).status).toBe(503);
  });
});
