/** @jest-environment node */

// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R002, WC198-R003
// Constitutional basis: C-023, C-059, C-063

import { NextRequest } from 'next/server';
import { DELETE, GET, PATCH, POST } from './route';
import { accessTokenFromRequest } from '@/lib/server-auth';

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));

const modelId = '7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11';

const context = (path?: string[]) => ({ params: Promise.resolve({ path }) });

function request(method: string, path: string, body?: string, headers: Record<string, string> = {}) {
  return new NextRequest(`http://localhost/api/admin/models/${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', Origin: 'http://localhost', ...headers },
    body,
  });
}

const upstream = (status: number, body?: unknown) =>
  new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });

describe('Founder model list proxy route', () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue('founder-token');
  });

  afterEach(() => {
    global.fetch = originalFetch;
    jest.restoreAllMocks();
  });

  it('needs a secure session and a same-origin request for a change', async () => {
    global.fetch = jest.fn();
    jest.mocked(accessTokenFromRequest).mockResolvedValue(undefined);
    expect((await GET(request('GET', ''), context([]))).status).toBe(401);

    jest.mocked(accessTokenFromRequest).mockResolvedValue('founder-token');
    const crossSite = await POST(request('POST', '', '{}', { Origin: 'https://evil.example' }), context([]));
    expect(crossSite.status).toBe(403);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('forwards the four operations with the bearer token and nothing else', async () => {
    const calls: { url: string; method: string; body?: unknown }[] = [];
    global.fetch = jest.fn(async (url: string | URL | Request, init?: RequestInit) => {
      calls.push({ url: String(url), method: String(init?.method), body: init?.body });
      return String(init?.method) === 'DELETE' ? upstream(204) : upstream(200, [{ modelId }]);
    }) as typeof fetch;

    expect((await GET(request('GET', ''), context([]))).status).toBe(200);
    expect((await POST(request('POST', '', '{"displayName":"A"}'), context([]))).status).toBe(200);
    expect((await PATCH(request('PATCH', modelId, '{"enabled":true}'), context([modelId]))).status).toBe(200);
    expect((await DELETE(request('DELETE', modelId), context([modelId]))).status).toBe(204);
    expect((await GET(request('GET', `provider-list/${modelId}`), context(['provider-list', modelId]))).status).toBe(
      200
    );

    expect(calls.map((call) => `${call.method} ${call.url}`)).toEqual([
      'GET http://localhost:5001/api/v1/admin/models',
      'POST http://localhost:5001/api/v1/admin/models',
      `PATCH http://localhost:5001/api/v1/admin/models/${modelId}`,
      `DELETE http://localhost:5001/api/v1/admin/models/${modelId}`,
      `GET http://localhost:5001/api/v1/admin/models/provider-list/${modelId}`,
    ]);
  });

  it('refuses a route that is not one of the four, a bad body, and relays the plain server sentence', async () => {
    global.fetch = jest.fn(async () =>
      upstream(400, { code: 'MODEL_INVALID', title: 'Model invalid', detail: 'The endpoint must be an https address.' })
    ) as typeof fetch;

    expect((await GET(request('GET', 'unknown/path'), context(['unknown', 'path']))).status).toBe(404);
    expect((await PATCH(request('PATCH', 'not-a-uuid', '{}'), context(['not-a-uuid']))).status).toBe(404);
    expect((await POST(request('POST', '', '[1]'), context([]))).status).toBe(400);
    expect(global.fetch).not.toHaveBeenCalled();

    const refused = await POST(request('POST', '', '{"endpointUrl":"http://x"}'), context([]));
    expect(refused.status).toBe(400);
    expect(await refused.json()).toMatchObject({
      code: 'MODEL_INVALID',
      detail: 'The endpoint must be an https address.',
    });
  });

  it('says the list is unavailable when the platform cannot be reached', async () => {
    global.fetch = jest.fn(async () => {
      throw new Error('connection refused');
    }) as typeof fetch;

    const result = await GET(request('GET', ''), context([]));

    expect(result.status).toBe(503);
    expect(await result.json()).toMatchObject({ code: 'MODEL_UNAVAILABLE' });
  });
});
