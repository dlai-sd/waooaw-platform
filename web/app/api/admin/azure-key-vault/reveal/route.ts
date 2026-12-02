// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R003
// Constitutional basis: C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { authorizeVaultCall, vaultFailure, vaultGet, vaultJson } from '@/lib/key-vault-access';
import { isValidSecretName } from '@/lib/key-vault-admin';
import { hasFreshFounderSignIn, versionFromSecretId } from '@/lib/key-vault-view';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { withServerFailureBoundary, readRequestJson } from '@/lib/server-failure-boundary';

const noStore = { 'Cache-Control': 'no-store' } as const;

// The Founder asked to see a secret's value when it is needed. It is shown only after a fresh Google (or multi-factor)
// sign-in, once per request, never stored by the portal, and each reveal leaves one audit line: the secret's name and
// version, never its value.
async function POSTHandler(request: NextRequest) {
  if (!isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return NextResponse.json({ title: 'Request origin is not permitted.' }, { status: 403, headers: noStore });
  const call = await authorizeVaultCall(request);
  if (!call.ok) return call.response;
  if (!hasFreshFounderSignIn(call.portalAccessToken))
    return NextResponse.json(
      { code: 'STEP_UP_REQUIRED', title: 'Sign in again to reveal a secret.' },
      { status: 403, headers: noStore }
    );
  const body = (await readRequestJson(request).catch(() => undefined)) as { name?: unknown } | undefined;
  const name = typeof body?.name === 'string' ? body.name.trim() : '';
  if (!isValidSecretName(name))
    return NextResponse.json({ title: 'Secret name is invalid.' }, { status: 400, headers: noStore });
  const response = await vaultGet(call, `/secrets/${encodeURIComponent(name)}?api-version=7.4`);
  if (!response.ok) return vaultFailure(response.status);
  const secret = await vaultJson<{ id: unknown; value: unknown }>(response);
  if (typeof secret.value !== 'string')
    return NextResponse.json({ title: 'Azure Key Vault could not be read.' }, { status: 502, headers: noStore });
  const version = typeof secret.id === 'string' ? versionFromSecretId(secret.id) : undefined;
  // biome-ignore lint/suspicious/noConsole: The reveal audit line goes to the same structured server log as every other record.
  console.info(
    JSON.stringify({
      level: 'info',
      event: 'web.admin.key_vault.reveal',
      environment: call.target.environment,
      secret: name,
      ...(version ? { version } : {}),
    })
  );
  return NextResponse.json({ name, ...(version ? { version } : {}), value: secret.value }, { headers: noStore });
}

export const POST = withServerFailureBoundary('web.admin.azure.key.vault.reveal_failed', POSTHandler);
