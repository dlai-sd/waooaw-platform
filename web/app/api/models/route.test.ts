/** @jest-environment node */

// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R003, WC198-R005
// Constitutional basis: C-023, C-049, C-059

import { NextRequest } from 'next/server';
import { GET } from './route';
import { accessTokenFromRequest } from '@/lib/server-auth';

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));

const request = () => new NextRequest('http://localhost/api/models');

describe('customer model list route', () => {
  const originalFetch = global.fetch;

  afterEach(() => {
    global.fetch = originalFetch;
    jest.restoreAllMocks();
  });

  it('gives a signed-out visitor nothing', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue(undefined);
    global.fetch = jest.fn();

    const result = await GET(request());

    expect(result.status).toBe(401);
    expect(await result.json()).toEqual({ items: [] });
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('passes the enabled models through as items, and an empty list when the platform fails', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue('customer-token');
    global.fetch = jest.fn(
      async () => new Response(JSON.stringify([{ modelId: 'm1' }]), { status: 200 })
    ) as typeof fetch;
    expect(await (await GET(request())).json()).toEqual({ items: [{ modelId: 'm1' }] });

    global.fetch = jest.fn(async () => new Response('{}', { status: 502 })) as typeof fetch;
    const failed = await GET(request());
    expect(failed.status).toBe(502);
    expect(await failed.json()).toMatchObject({ items: [] });

    global.fetch = jest.fn(async () => {
      throw new Error('down');
    }) as typeof fetch;
    expect((await GET(request())).status).toBe(503);
  });
});
