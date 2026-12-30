/** @jest-environment node */

// covers WC232 S12 R08-03, P04-A03-02: the erasure proxy forwards only the existing route, is same-origin guarded, and relays codes.
import { NextRequest } from 'next/server';

const accessTokenFromRequest = jest.fn();
jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest }));

const relationshipId = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';
const params = (lessonId = 'l-1') => ({ params: Promise.resolve({ relationshipId, lessonId }) });
const request = (headers: Record<string, string> = { origin: 'http://localhost' }) =>
  new NextRequest(`http://localhost/api/relationships/${relationshipId}/learning-ledger/lessons/l-1/erasure`, {
    method: 'POST',
    headers,
  });

describe('learning ledger erasure proxy', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    accessTokenFromRequest.mockResolvedValue('server-token');
  });

  it('forwards to the existing erasure route and relays the flag-off code', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue(new Response(JSON.stringify({ code: 'owner_evidence_not_enabled' }), { status: 404 }));
    const { POST } = await import('./route');
    const response = await POST(request(), params());
    expect(response.status).toBe(404);
    expect(await response.json()).toEqual({ code: 'owner_evidence_not_enabled' });
    const [url, init] = (global.fetch as jest.Mock).mock.calls[0];
    expect(url).toContain(`/relationships/${relationshipId}/learning-ledger/lessons/l-1/erasure`);
    expect(init.method).toBe('POST');
  });

  it('refuses a cross-origin call without calling upstream', async () => {
    global.fetch = jest.fn();
    const { POST } = await import('./route');
    const response = await POST(request({ origin: 'http://evil.example' }), params());
    expect(response.status).toBe(403);
    expect(global.fetch).not.toHaveBeenCalled();
  });
});
