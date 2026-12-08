/** @jest-environment node */

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003

import { NextRequest } from 'next/server';
import { accessTokenFromRequest } from '@/lib/server-auth';

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));

const relationshipId = '77699132-98cf-4cb2-b53d-6a2e1f0c7f92';
const params = { params: Promise.resolve({ relationshipId }) };
const url = `http://localhost/api/relationships/${relationshipId}/expert-name`;
const put = (body: unknown, headers: Record<string, string> = { origin: 'http://localhost' }) =>
  new NextRequest(url, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
  });

describe('Expert name proxy', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.restoreAllMocks();
  });

  it('needs a secure session', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue(undefined);
    const { GET, PUT } = await import('./route');

    expect((await GET(new NextRequest(url), params)).status).toBe(401);
    expect((await PUT(put({ name: 'Mitra' }), params)).status).toBe(401);
  });

  it('refuses a name the server would refuse, without calling it', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue('access-token');
    const fetchMock = jest.spyOn(global, 'fetch');
    const { PUT } = await import('./route');

    for (const name of ['x', '<b>Mitra</b>', 'a'.repeat(25), 42])
      expect((await PUT(put({ name }), params)).status).toBe(400);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('sends only the cleaned name, with the access token, and returns the answer', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue('access-token');
    const fetchMock = jest
      .spyOn(global, 'fetch')
      .mockResolvedValue(new Response(JSON.stringify({ name: 'Dima K', isDefault: false }), { status: 200 }));
    const { PUT } = await import('./route');

    const response = await PUT(put({ name: '  Dima   K ' }), params);

    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ name: 'Dima K', isDefault: false });
    const [target, init] = fetchMock.mock.calls[0];
    expect(String(target)).toContain(`/api/v1/employment/relationships/${relationshipId}/expert-name`);
    expect(JSON.parse(String(init?.body))).toEqual({ name: 'Dima K' });
    expect((init?.headers as Record<string, string>).Authorization).toBe('Bearer access-token');
  });

  it('turns a failed save into a plain answer and does not accept another origin', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue('access-token');
    jest.spyOn(global, 'fetch').mockResolvedValue(new Response('{}', { status: 500 }));
    const { PUT } = await import('./route');

    expect((await PUT(put({ name: 'Mitra' }), params)).status).toBe(502);
    expect((await PUT(put({ name: 'Mitra' }, { origin: 'https://evil.example' }), params)).status).toBe(403);
  });
});
