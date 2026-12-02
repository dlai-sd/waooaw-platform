/** @jest-environment node */
import type { NextRequest } from 'next/server';
import { GET, POST } from './route';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { isAuthorizedAzureVaultToken, keyVaultTarget } from '@/lib/key-vault-admin';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { noPlatformAccess } from '@/lib/platform-access';

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));
jest.mock('@/lib/platform-access-server', () => ({ resolvePlatformAccess: jest.fn() }));
jest.mock('@/lib/key-vault-admin', () => ({
  isAuthorizedAzureVaultToken: jest.fn(),
  isValidSecretName: (name: string) => /^[0-9A-Za-z-]{1,127}$/.test(name),
  keyVaultTarget: jest.fn(),
}));

const target = {
  clientId: 'client',
  environment: 'demo' as const,
  tenantId: 'tenant',
  vaultUrl: 'https://kv-waooaw-demo.vault.azure.net',
};

beforeEach(() => {
  process.env.NEXTAUTH_URL = 'https://portal.example';
  jest.mocked(accessTokenFromRequest).mockResolvedValue('portal-token');
  jest.mocked(resolvePlatformAccess).mockResolvedValue({ ...noPlatformAccess, founder: true });
  jest.mocked(isAuthorizedAzureVaultToken).mockReturnValue(true);
  jest.mocked(keyVaultTarget).mockReturnValue(target);
  global.fetch = jest.fn().mockResolvedValue(new Response('{}', { status: 200 }));
});

function request(body: unknown, origin: string | undefined = 'https://portal.example') {
  return {
    headers: new Headers({
      Authorization: 'Bearer azure-token',
      'Content-Type': 'application/json',
      ...(origin ? { Origin: origin } : {}),
    }),
    json: async () => body,
    nextUrl: new URL('https://portal.example/api/admin/azure-key-vault'),
  } as NextRequest;
}

test('writes a secret without returning its value', async () => {
  const response = await POST(request({ name: 'razorpay-test-key-secret', value: 'sensitive-value' }));
  expect(response.status).toBe(200);
  expect(await response.json()).toEqual({ name: 'razorpay-test-key-secret', environment: 'demo', status: 'SAVED' });
  expect(global.fetch).toHaveBeenCalledWith(
    'https://kv-waooaw-demo.vault.azure.net/secrets/razorpay-test-key-secret?api-version=7.4',
    expect.objectContaining({ method: 'PUT', body: expect.stringContaining('sensitive-value') })
  );
});

test('rejects cross-origin and unauthorized portal requests before Azure', async () => {
  expect((await POST(request({ name: 'valid-name', value: 'value' }, 'https://attacker.example'))).status).toBe(403);
  jest.mocked(resolvePlatformAccess).mockResolvedValue(noPlatformAccess);
  expect((await POST(request({ name: 'valid-name', value: 'value' }))).status).toBe(403);
  expect(global.fetch).not.toHaveBeenCalled();
});

test('accepts a proxy-preserved same-origin browser request when Origin is omitted', async () => {
  const sameOriginRequest = request({ name: 'razorpay-test-key-id', value: 'sensitive-value' }, undefined);
  sameOriginRequest.headers.set('Sec-Fetch-Site', 'same-origin');

  expect((await POST(sameOriginRequest)).status).toBe(200);
});

test('prefers trusted browser fetch metadata when a proxy rewrites Origin', async () => {
  const sameOriginRequest = request(
    { name: 'razorpay-test-key-id', value: 'sensitive-value' },
    'http://localhost:3000'
  );
  sameOriginRequest.headers.set('Sec-Fetch-Site', 'same-origin');

  expect((await POST(sameOriginRequest)).status).toBe(200);
});

test('rejects browser requests identified as cross-site', async () => {
  const crossSiteRequest = request({ name: 'razorpay-test-key-id', value: 'sensitive-value' });
  crossSiteRequest.headers.set('Sec-Fetch-Site', 'cross-site');

  expect((await POST(crossSiteRequest)).status).toBe(403);
});

test('accepts a canonical same-origin referrer when Origin is omitted', async () => {
  const sameOriginRequest = request({ name: 'razorpay-test-key-id', value: 'sensitive-value' }, undefined);
  sameOriginRequest.headers.set('Referer', 'https://portal.example/admin/azure-key-vault');

  expect((await POST(sameOriginRequest)).status).toBe(200);
});

test('rejects a token for another Azure identity and invalid names', async () => {
  jest.mocked(isAuthorizedAzureVaultToken).mockReturnValue(false);
  expect((await POST(request({ name: 'valid-name', value: 'value' }))).status).toBe(403);
  jest.mocked(isAuthorizedAzureVaultToken).mockReturnValue(true);
  expect((await POST(request({ name: '../invalid', value: 'value' }))).status).toBe(400);
  expect(global.fetch).not.toHaveBeenCalled();
});

const vault = 'https://kv-waooaw-demo.vault.azure.net';
const version = 'c'.repeat(32);

function getRequest(query = '') {
  return {
    headers: new Headers({ Authorization: 'Bearer azure-token' }),
    nextUrl: new URL(`https://portal.example/api/admin/azure-key-vault${query}`),
  } as NextRequest;
}

test('lists secret names with when they changed, following the vault paging, and no values', async () => {
  global.fetch = jest
    .fn()
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          value: [{ id: `${vault}/secrets/razorpay-test-key-id`, attributes: { created: 100, updated: 200 } }],
          nextLink: `${vault}/secrets?api-version=7.4&$skiptoken=page2`,
        })
      )
    )
    .mockResolvedValueOnce(
      new Response(JSON.stringify({ value: [{ id: `${vault}/secrets/razorpay-test-key-secret`, attributes: {} }] }))
    );

  const response = await GET(getRequest());

  expect(response.status).toBe(200);
  const body = (await response.json()) as { environment: string; items: Array<{ name: string; kind: string }> };
  expect(body.items.map((item) => [item.name, item.kind])).toEqual([
    ['razorpay-test-key-id', 'identifier'],
    ['razorpay-test-key-secret', 'secret'],
  ]);
  expect(JSON.stringify(body)).not.toContain('value');
  expect(jest.mocked(global.fetch).mock.calls[1][0]).toBe(`${vault}/secrets?api-version=7.4&$skiptoken=page2`);
});

test('shows an identifier in full and masks a credential, with the version history', async () => {
  global.fetch = jest
    .fn()
    .mockImplementation(async (url: string) =>
      String(url).includes('/versions')
        ? new Response(JSON.stringify({ value: [{ id: `${vault}/secrets/x/${version}`, attributes: { created: 5 } }] }))
        : new Response(
            JSON.stringify({ id: `${vault}/secrets/x/${version}`, value: 'rzp_test_Abc123-secret-material-9876' })
          )
    );

  const credential = await GET(getRequest('?name=razorpay-test-key-secret'));
  const credentialBody = (await credential.json()) as {
    version: string;
    view: Record<string, unknown>;
    versions: unknown[];
  };

  expect(credentialBody.version).toBe(version);
  expect(credentialBody.view).toMatchObject({ kind: 'secret', lastFour: '9876' });
  expect(JSON.stringify(credentialBody)).not.toContain('secret-material');
  expect(credentialBody.versions).toHaveLength(1);

  const identifier = await GET(getRequest('?name=razorpay-test-key-id'));
  expect(((await identifier.json()) as { view: { value: string } }).view.value).toContain('rzp_test_Abc123');
});

test('refuses a read without the Founder grant or the Azure sign-in, and an invalid name', async () => {
  jest.mocked(isAuthorizedAzureVaultToken).mockReturnValue(false);
  expect((await GET(getRequest())).status).toBe(403);
  jest.mocked(isAuthorizedAzureVaultToken).mockReturnValue(true);
  jest.mocked(resolvePlatformAccess).mockResolvedValue(noPlatformAccess);
  expect((await GET(getRequest())).status).toBe(403);
  jest.mocked(resolvePlatformAccess).mockResolvedValue({ ...noPlatformAccess, founder: true });
  expect((await GET(getRequest('?name=../bad'))).status).toBe(400);
  expect(global.fetch).not.toHaveBeenCalled();
});

test('says which refusal Azure gave when a read fails', async () => {
  global.fetch = jest.fn().mockResolvedValue(new Response('{}', { status: 403 }));
  expect((await GET(getRequest())).status).toBe(403);
  global.fetch = jest.fn().mockResolvedValue(new Response('{}', { status: 500 }));
  expect((await GET(getRequest())).status).toBe(502);
});

test('a write reports the version Azure created', async () => {
  global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({ id: `${vault}/secrets/x/${version}` })));

  const response = await POST(request({ name: 'razorpay-test-key-secret', value: 'sensitive-value' }));

  expect(await response.json()).toEqual({
    name: 'razorpay-test-key-secret',
    environment: 'demo',
    status: 'SAVED',
    version,
  });
});
