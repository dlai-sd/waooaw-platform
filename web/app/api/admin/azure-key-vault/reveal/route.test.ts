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
  isValidSecretName: (name: string) => /^[0-9A-Za-z-]{1,127}$/.test(name),
  keyVaultTarget: jest.fn(),
}));

const target = {
  clientId: 'c',
  environment: 'demo' as const,
  tenantId: 't',
  vaultUrl: 'https://kv-waooaw-demo.vault.azure.net',
};
const version = 'd'.repeat(32);
const now = Math.floor(Date.now() / 1000);
const portalToken = (claims: Record<string, unknown>) =>
  `h.${Buffer.from(JSON.stringify(claims)).toString('base64url')}.s`;

function request(body: unknown, origin = 'https://portal.example') {
  return {
    headers: new Headers({ Authorization: 'Bearer azure-token', 'Content-Type': 'application/json', Origin: origin }),
    json: async () => body,
    nextUrl: new URL('https://portal.example/api/admin/azure-key-vault/reveal'),
  } as NextRequest;
}

beforeEach(() => {
  process.env.NEXTAUTH_URL = 'https://portal.example';
  jest.mocked(accessTokenFromRequest).mockResolvedValue(portalToken({ auth_time: now - 30, idp: 'google' }));
  jest.mocked(resolvePlatformAccess).mockResolvedValue({ ...noPlatformAccess, founder: true });
  jest.mocked(isAuthorizedAzureVaultToken).mockReturnValue(true);
  jest.mocked(keyVaultTarget).mockReturnValue(target);
  global.fetch = jest
    .fn()
    .mockResolvedValue(
      new Response(JSON.stringify({ id: `${target.vaultUrl}/secrets/x/${version}`, value: 'the-full-value' }))
    );
});

test('shows the full value after a fresh sign-in and logs the name and version, never the value', async () => {
  const info = jest.spyOn(console, 'info').mockImplementation(() => {});

  const response = await POST(request({ name: 'razorpay-test-key-secret' }));

  expect(response.status).toBe(200);
  expect(await response.json()).toEqual({ name: 'razorpay-test-key-secret', version, value: 'the-full-value' });
  const logged = JSON.parse(String(info.mock.calls[0][0]));
  expect(logged).toMatchObject({ event: 'web.admin.key_vault.reveal', secret: 'razorpay-test-key-secret', version });
  expect(JSON.stringify(info.mock.calls)).not.toContain('the-full-value');
  info.mockRestore();
});

test('asks for a fresh sign-in when the Founder signed in more than five minutes ago', async () => {
  jest.mocked(accessTokenFromRequest).mockResolvedValue(portalToken({ auth_time: now - 900, idp: 'google' }));

  const response = await POST(request({ name: 'razorpay-test-key-secret' }));

  expect(response.status).toBe(403);
  expect(((await response.json()) as { code: string }).code).toBe('STEP_UP_REQUIRED');
  expect(global.fetch).not.toHaveBeenCalled();
});

test('refuses another origin, a non-Founder and an invalid name before Azure is asked', async () => {
  expect((await POST(request({ name: 'valid-name' }, 'https://attacker.example'))).status).toBe(403);
  expect((await POST(request({ name: '../bad' }))).status).toBe(400);
  jest.mocked(resolvePlatformAccess).mockResolvedValue(noPlatformAccess);
  expect((await POST(request({ name: 'valid-name' }))).status).toBe(403);
  expect(global.fetch).not.toHaveBeenCalled();
});
