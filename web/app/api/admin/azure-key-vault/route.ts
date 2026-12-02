import { withServerFailureBoundary, readRequestJson } from '@/lib/server-failure-boundary';
import { type NextRequest, NextResponse } from 'next/server';
import { isAuthorizedAzureVaultToken, isValidSecretName, keyVaultTarget } from '@/lib/key-vault-admin';
import { authorizeVaultCall, vaultFailure, vaultGet, vaultJson } from '@/lib/key-vault-access';
import { summarizeVaultList, summarizeVersions, versionFromSecretId, viewValue } from '@/lib/key-vault-view';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { accessTokenFromRequest } from '@/lib/server-auth';

const MAX_SECRET_VALUE_LENGTH = 16_384;
const writeWindows = new Map<string, number[]>();

function sameOrigin(request: NextRequest): boolean {
  const fetchSite = request.headers.get('sec-fetch-site');
  if (fetchSite) return fetchSite === 'same-origin';
  const origin = request.headers.get('origin');
  const expectedOrigin = new URL(process.env.NEXTAUTH_URL ?? request.nextUrl.origin).origin;
  if (origin) {
    try {
      return new URL(origin).origin === expectedOrigin;
    } catch {
      return false;
    }
  }
  const referer = request.headers.get('referer');
  if (!referer) return false;
  try {
    return new URL(referer).origin === expectedOrigin;
  } catch {
    return false;
  }
}

function withinWriteLimit(subject: string, now = Date.now()): boolean {
  const recent = (writeWindows.get(subject) ?? []).filter((timestamp) => now - timestamp < 60_000);
  if (recent.length >= 5) return false;
  recent.push(now);
  writeWindows.set(subject, recent);
  return true;
}

async function POSTHandler(request: NextRequest) {
  if (!sameOrigin(request)) {
    return NextResponse.json({ title: 'Request origin is not permitted.' }, { status: 403 });
  }
  const portalAccessToken = await accessTokenFromRequest(request);
  if (!portalAccessToken || !(await resolvePlatformAccess(portalAccessToken)).founder) {
    return NextResponse.json({ title: 'Azure Key Vault administration is not permitted.' }, { status: 403 });
  }
  const target = keyVaultTarget();
  if (!target) {
    return NextResponse.json({ title: 'Azure Key Vault is unavailable in this environment.' }, { status: 503 });
  }
  const authorization = request.headers.get('authorization');
  const azureAccessToken = authorization?.startsWith('Bearer ') ? authorization.slice(7) : '';
  if (!azureAccessToken || !isAuthorizedAzureVaultToken(azureAccessToken, target)) {
    return NextResponse.json({ title: 'Sign in to Azure with the authorized administrator account.' }, { status: 403 });
  }
  const body = (await readRequestJson(request).catch(() => undefined)) as
    | { name?: unknown; value?: unknown }
    | undefined;
  const name = typeof body?.name === 'string' ? body.name.trim() : '';
  const value = typeof body?.value === 'string' ? body.value : '';
  if (!isValidSecretName(name) || value.length < 1 || value.length > MAX_SECRET_VALUE_LENGTH) {
    return NextResponse.json({ title: 'Secret name or value is invalid.' }, { status: 400 });
  }
  const subject = `${target.environment}:${name}`;
  if (!withinWriteLimit(subject)) {
    return NextResponse.json({ title: 'Too many writes. Wait before trying again.' }, { status: 429 });
  }
  const response = await fetch(`${target.vaultUrl}/secrets/${encodeURIComponent(name)}?api-version=7.4`, {
    method: 'PUT',
    headers: {
      Authorization: `Bearer ${azureAccessToken}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      value,
      tags: {
        environment: target.environment,
        updatedVia: 'waooaw-customer-portal',
      },
    }),
    cache: 'no-store',
  });
  if (!response.ok) {
    return NextResponse.json(
      {
        title: response.status === 403 ? 'Azure denied this write.' : 'Azure Key Vault could not save the secret.',
      },
      { status: response.status === 403 ? 403 : 502 }
    );
  }
  const saved = await vaultJson<{ id: unknown }>(response);
  const version = typeof saved.id === 'string' ? versionFromSecretId(saved.id) : undefined;
  return NextResponse.json(
    { name, environment: target.environment, status: 'SAVED', ...(version ? { version } : {}) },
    { headers: { 'Cache-Control': 'no-store' } }
  );
}

export const POST = withServerFailureBoundary('web.admin.azure.key.vault.post_failed', POSTHandler);

// WC-190 R003: the Founder can see which secrets exist, when they changed and which version is current. A value of an
// identifier (a key id, a client id) is shown; a credential is shown as its last four characters and a fingerprint.
async function GETHandler(request: NextRequest) {
  const call = await authorizeVaultCall(request);
  if (!call.ok) return call.response;
  const name = request.nextUrl.searchParams.get('name');
  if (name === null) {
    const items: unknown[] = [];
    let next: string | undefined = '/secrets?api-version=7.4&maxresults=25';
    for (let page = 0; next && page < 20; page += 1) {
      const response = await vaultGet(call, next);
      if (!response.ok) return vaultFailure(response.status);
      const body = await vaultJson<{ value: unknown[]; nextLink: unknown }>(response);
      items.push(...(Array.isArray(body.value) ? body.value : []));
      next =
        typeof body.nextLink === 'string' && body.nextLink.startsWith(call.target.vaultUrl)
          ? body.nextLink.slice(call.target.vaultUrl.length)
          : undefined;
    }
    return NextResponse.json(
      { environment: call.target.environment, items: summarizeVaultList(items) },
      { headers: { 'Cache-Control': 'no-store' } }
    );
  }
  if (!isValidSecretName(name))
    return NextResponse.json(
      { title: 'Secret name is invalid.' },
      { status: 400, headers: { 'Cache-Control': 'no-store' } }
    );
  const [current, versions] = await Promise.all([
    vaultGet(call, `/secrets/${encodeURIComponent(name)}?api-version=7.4`),
    vaultGet(call, `/secrets/${encodeURIComponent(name)}/versions?api-version=7.4&maxresults=25`),
  ]);
  if (!current.ok) return vaultFailure(current.status);
  const body = await vaultJson<{ id: unknown; value: unknown }>(current);
  const value = typeof body.value === 'string' ? body.value : '';
  const versionBody = await vaultJson<{ value: unknown[] }>(versions);
  return NextResponse.json(
    {
      name,
      version: typeof body.id === 'string' ? versionFromSecretId(body.id) : undefined,
      view: viewValue(name, value),
      versions: versions.ok ? summarizeVersions(versionBody.value) : [],
    },
    { headers: { 'Cache-Control': 'no-store' } }
  );
}

export const GET = withServerFailureBoundary('web.admin.azure.key.vault.get_failed', GETHandler);
