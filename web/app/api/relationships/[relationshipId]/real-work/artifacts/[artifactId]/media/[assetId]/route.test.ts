/** @jest-environment node */

// covers M04-A04-01, M04-A04-02, ADD-13: the owner media route streams only a renderable image from the authorised read and otherwise answers 404.
import { NextRequest } from 'next/server';

const accessTokenFromRequest = jest.fn();
jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest }));

const relationshipId = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';
const artifactId = '5f33925b-fb0c-4366-8414-7f85309639b9';
const paramsOf = (assetId: string) => ({ params: Promise.resolve({ relationshipId, artifactId, assetId }) });
const request = () => new NextRequest('http://localhost/x');

describe('owner artifact media proxy', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    accessTokenFromRequest.mockResolvedValue('server-token');
  });

  it('streams a renderable image privately with the caller token', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue(
        new Response(new Uint8Array([1, 2]), { status: 200, headers: { 'content-type': 'image/png' } })
      );
    const { GET } = await import('./route');
    const response = await GET(request(), paramsOf('asset-1'));
    expect(response.status).toBe(200);
    expect(response.headers.get('cache-control')).toBe('private, no-store');
    const [url, init] = (global.fetch as jest.Mock).mock.calls[0];
    expect(url).toContain(`/real-work/artifacts/${artifactId}/media/asset-1`);
    expect(init.headers.Authorization).toBe('Bearer server-token');
  });

  it('answers 404 for a refused read and for a type a browser should not render', async () => {
    const { GET } = await import('./route');
    global.fetch = jest.fn().mockResolvedValue(new Response('{}', { status: 404 }));
    expect((await GET(request(), paramsOf('asset-1'))).status).toBe(404);
    global.fetch = jest
      .fn()
      .mockResolvedValue(new Response('<b>', { status: 200, headers: { 'content-type': 'text/html' } }));
    expect((await GET(request(), paramsOf('asset-1'))).status).toBe(404);
  });

  it('refuses an unsafe asset id without calling the platform and requires a session', async () => {
    global.fetch = jest.fn();
    const { GET } = await import('./route');
    expect((await GET(request(), paramsOf('..%2Fx'))).status).toBe(404);
    expect(global.fetch).not.toHaveBeenCalled();
    accessTokenFromRequest.mockResolvedValue(null);
    expect((await GET(request(), paramsOf('asset-1'))).status).toBe(401);
  });
});
