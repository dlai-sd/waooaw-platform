/** @jest-environment node */

import { NextRequest } from 'next/server';
import { identityProblem, replaceConversationWidthPercent } from '@/lib/api/identity';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { PUT } from './route';

jest.mock('@/lib/api/identity', () => ({ identityProblem: jest.fn(), replaceConversationWidthPercent: jest.fn() }));
jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));
jest.mock('@/lib/server-failure-boundary', () => ({
  readRequestJson: (request: Request) => request.json(),
  withServerFailureBoundary: (_event: string, handler: unknown) => handler,
}));

function request(body: unknown, origin = 'https://waooaw.test') {
  return new NextRequest('https://waooaw.test/api/identity/workspace-layout', {
    method: 'PUT',
    headers: { origin, 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
}

describe('workspace layout BFF', () => {
  const priorOrigin = process.env.NEXTAUTH_URL;
  beforeEach(() => {
    jest.clearAllMocks();
    process.env.NEXTAUTH_URL = 'https://waooaw.test';
    jest.mocked(accessTokenFromRequest).mockResolvedValue('synthetic-access-token');
    jest.mocked(replaceConversationWidthPercent).mockResolvedValue({ conversationWidthPercent: 55 } as never);
  });
  afterAll(() => {
    if (priorOrigin === undefined) Reflect.deleteProperty(process.env, 'NEXTAUTH_URL');
    else process.env.NEXTAUTH_URL = priorOrigin;
  });

  it('saves a valid conversation width for the signed-in customer', async () => {
    const response = await PUT(request({ conversationWidthPercent: 55 }));

    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ conversationWidthPercent: 55 });
    expect(replaceConversationWidthPercent).toHaveBeenCalledWith('synthetic-access-token', 55);
  });

  it.each([34, 76, 50.5, '50', null, undefined])('rejects %p as a conversation width', async (value) => {
    const response = await PUT(request({ conversationWidthPercent: value }));

    expect(response.status).toBe(400);
    expect(replaceConversationWidthPercent).not.toHaveBeenCalled();
  });

  it('rejects a body that is not an object', async () => {
    expect((await PUT(request(null))).status).toBe(400);
    expect(replaceConversationWidthPercent).not.toHaveBeenCalled();
  });

  it('requires a secure sign in', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue(undefined);

    expect((await PUT(request({ conversationWidthPercent: 55 }))).status).toBe(401);
    expect(replaceConversationWidthPercent).not.toHaveBeenCalled();
  });

  it('refuses a cross-origin request', async () => {
    expect((await PUT(request({ conversationWidthPercent: 55 }, 'https://other.test'))).status).toBe(403);
    expect(replaceConversationWidthPercent).not.toHaveBeenCalled();
  });

  it('returns the upstream problem status and body', async () => {
    jest.mocked(replaceConversationWidthPercent).mockRejectedValue(new Error('conflict'));
    jest.mocked(identityProblem).mockResolvedValue({ status: 409, body: { code: 'IDENTITY_VERSION_CONFLICT' } });

    const response = await PUT(request({ conversationWidthPercent: 55 }));

    expect(response.status).toBe(409);
    expect(await response.json()).toEqual({ code: 'IDENTITY_VERSION_CONFLICT' });
  });
});
