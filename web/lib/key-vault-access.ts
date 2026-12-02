import 'server-only';

// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R003
// Constitutional basis: C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { isAuthorizedAzureVaultToken, keyVaultTarget, type KeyVaultTarget } from '@/lib/key-vault-admin';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { logServerFailure } from '@/lib/server-failure';
import { accessTokenFromRequest } from '@/lib/server-auth';

const noStore = { 'Cache-Control': 'no-store' } as const;

export type VaultCall =
  | { ok: true; target: KeyVaultTarget; azureAccessToken: string; portalAccessToken: string }
  | { ok: false; response: NextResponse };

const denied = (title: string, status: number, code?: string) =>
  NextResponse.json({ title, ...(code ? { code } : {}) }, { status, headers: noStore });

// The same three gates the write route applies: the platform Founder grant, an approved vault target for this
// environment, and the authorized administrator's own Azure sign-in token.
export async function authorizeVaultCall(request: NextRequest): Promise<VaultCall> {
  const portalAccessToken = await accessTokenFromRequest(request);
  if (!portalAccessToken || !(await resolvePlatformAccess(portalAccessToken)).founder)
    return { ok: false, response: denied('Azure Key Vault administration is not permitted.', 403) };
  const target = keyVaultTarget();
  if (!target) return { ok: false, response: denied('Azure Key Vault is unavailable in this environment.', 503) };
  const authorization = request.headers.get('authorization');
  const azureAccessToken = authorization?.startsWith('Bearer ') ? authorization.slice(7) : '';
  if (!azureAccessToken || !isAuthorizedAzureVaultToken(azureAccessToken, target))
    return { ok: false, response: denied('Sign in to Azure with the authorized administrator account.', 403) };
  return { ok: true, target, azureAccessToken, portalAccessToken };
}

export async function vaultGet(call: Extract<VaultCall, { ok: true }>, path: string): Promise<Response> {
  return fetch(`${call.target.vaultUrl}${path}`, {
    headers: { Authorization: `Bearer ${call.azureAccessToken}` },
    cache: 'no-store',
  });
}

export const vaultFailure = (status: number) =>
  denied(
    status === 403
      ? 'Azure denied this read.'
      : status === 404
        ? 'That secret does not exist.'
        : 'Azure Key Vault could not be read.',
    status === 403 || status === 404 ? status : 502
  );

// An answer from Azure that is not JSON is logged as a failure and read as empty, so the caller answers with its own refusal.
export async function vaultJson<T extends object>(response: Response): Promise<Partial<T>> {
  try {
    return (await response.json()) as Partial<T>;
  } catch (error) {
    logServerFailure('web.admin.key_vault.response_invalid', error, { status: response.status });
    return {};
  }
}
