/** @jest-environment node */

// covers WC232-R005: the browser route forwards the Idempotency-Key, relays 423/409/404 codes and refuses a skill.
import { NextRequest } from 'next/server';

const accessTokenFromRequest = jest.fn();
jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest }));

const relationshipId = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';
const key = '5f33925b-fb0c-4366-8414-7f85309639b9';
const params = { params: Promise.resolve({ relationshipId }) };
const body = {
  schemaVersion: '1.0',
  contributionKind: 'TEXT',
  text: 'hi',
  contextVersion: 'c',
  payloadDigest: 'a'.repeat(64),
};

const request = (payload: unknown, headers: Record<string, string> = { 'Idempotency-Key': key }) =>
  new NextRequest(`http://localhost/api/conversations/${relationshipId}/contributions`, {
    method: 'POST',
    headers: { origin: 'http://localhost', ...headers },
    body: JSON.stringify(payload),
  });

describe('contributions proxy', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    accessTokenFromRequest.mockResolvedValue('server-token');
  });

  it('forwards the body and the Idempotency-Key to the neutral route', async () => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({ operationId: 'op' }), { status: 202 }));
    const { POST } = await import('./route');
    const response = await POST(request(body), params);
    expect(response.status).toBe(202);
    const [url, init] = (global.fetch as jest.Mock).mock.calls[0];
    expect(url).toContain(`/api/v1/employment/relationships/${relationshipId}/conversation/contributions`);
    expect(init.headers['Idempotency-Key']).toBe(key);
  });

  it('forwards a supported locale header and drops an unsupported one (M07-A08-01)', async () => {
    global.fetch = jest
      .fn()
      .mockImplementation(async () => new Response(JSON.stringify({ operationId: 'op' }), { status: 202 }));
    const { POST } = await import('./route');
    await POST(request(body, { 'Idempotency-Key': key, 'X-Customer-Locale': 'hi-IN' }), params);
    await POST(request(body, { 'Idempotency-Key': key, 'X-Customer-Locale': 'xx-IN' }), params);
    const calls = (global.fetch as jest.Mock).mock.calls;
    expect(calls[0][1].headers['X-Customer-Locale']).toBe('hi-IN');
    expect(calls[1][1].headers['X-Customer-Locale']).toBeUndefined();
  });

  it('refuses a body that names a skill and does not call upstream', async () => {
    global.fetch = jest.fn();
    const { POST } = await import('./route');
    const response = await POST(request({ ...body, skillId: 'any' }), params);
    expect(response.status).toBe(400);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('refuses a missing Idempotency-Key and an unauthenticated caller', async () => {
    global.fetch = jest.fn();
    const { POST } = await import('./route');
    expect((await POST(request(body, {}), params)).status).toBe(400);
    accessTokenFromRequest.mockResolvedValue(null);
    expect((await POST(request(body), params)).status).toBe(401);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it.each([
    [423, 'stop_active'],
    [409, 'context_stale'],
    [409, 'CONVERSATION_SKILL_SELECTION_REQUIRED'],
    [404, 'not_accessible'],
  ])('relays upstream %i %s with its code', async (status, code) => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({ code }), { status }));
    const { POST } = await import('./route');
    const response = await POST(request(body), params);
    expect(response.status).toBe(status);
    expect((await response.json()).code).toBe(code);
  });
});
