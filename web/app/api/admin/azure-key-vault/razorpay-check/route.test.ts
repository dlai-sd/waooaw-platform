/** @jest-environment node */
import type { NextRequest } from 'next/server';
import { POST } from './route';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { isAuthorizedAzureVaultToken, keyVaultTarget } from '@/lib/key-vault-admin';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { noPlatformAccess } from '@/lib/platform-access';

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));
jest.mock('@/lib/platform-access-server', () => ({ resolvePlatformAccess: jest.fn() }));
jest.mock('@/lib/key-vault-admin', () => ({
  isAuthorizedAzureVaultToken: jest.fn(),
  isValidSecretName: () => true,
  keyVaultTarget: jest.fn(),
}));

const target = {
  clientId: 'c',
  environment: 'demo' as const,
  tenantId: 't',
  vaultUrl: 'https://kv-waooaw-demo.vault.azure.net',
};

function request(origin = 'https://portal.example') {
  return {
    headers: new Headers({ Authorization: 'Bearer azure-token', Origin: origin }),
    json: async () => ({}),
    nextUrl: new URL('https://portal.example/api/admin/azure-key-vault/razorpay-check'),
  } as NextRequest;
}

beforeEach(() => {
  process.env.NEXTAUTH_URL = 'https://portal.example';
  jest.mocked(accessTokenFromRequest).mockResolvedValue('portal-token');
  jest.mocked(resolvePlatformAccess).mockResolvedValue({ ...noPlatformAccess, founder: true });
  jest.mocked(isAuthorizedAzureVaultToken).mockReturnValue(true);
  jest.mocked(keyVaultTarget).mockReturnValue(target);
});

test('reads the key pair from the vault, asks Razorpay once, and returns only the verdict', async () => {
  global.fetch = jest.fn().mockImplementation(async (url: string) => {
    if (String(url).includes('razorpay-test-key-id')) return new Response(JSON.stringify({ value: 'rzp_test_Abc' }));
    if (String(url).includes('razorpay-test-key-secret')) return new Response(JSON.stringify({ value: 'very-secret' }));
    return new Response('{}', { status: 500 });
  });

  const response = await POST(request());

  expect(response.status).toBe(200);
  const body = await response.json();
  expect(body).toMatchObject({
    provider: 'razorpay',
    result: 'PROVIDER_ERROR',
    httpStatus: 500,
    mode: 'test',
    keyId: 'rzp_test_Abc',
  });
  expect(JSON.stringify(body)).not.toContain('very-secret');
});

test('stops when a key is missing from the vault and for another origin or a non-Founder', async () => {
  global.fetch = jest.fn().mockResolvedValue(new Response('{}', { status: 404 }));
  expect((await POST(request())).status).toBe(404);
  expect((await POST(request('https://attacker.example'))).status).toBe(403);
  jest.mocked(resolvePlatformAccess).mockResolvedValue(noPlatformAccess);
  expect((await POST(request())).status).toBe(403);
});
