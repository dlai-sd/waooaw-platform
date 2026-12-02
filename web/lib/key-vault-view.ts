// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R003
// Constitutional basis: C-023, C-059, C-063

import { createHash } from 'node:crypto';

// Names whose value is an identifier, not a credential: the Founder may read these in full.
const identifierName = /(^|-)(key-id|client-id|app-id|account-id|tenant-id|merchant-id|username|url|host|domain)$/;

export type VaultSecretKind = 'identifier' | 'secret';

export function secretKind(name: string): VaultSecretKind {
  return identifierName.test(name.toLowerCase()) ? 'identifier' : 'secret';
}

export function nameFromSecretId(id: string): string | undefined {
  const match = /\/secrets\/([0-9A-Za-z-]{1,127})(?:\/[0-9a-f]{32})?$/.exec(id);
  return match?.[1];
}

export function versionFromSecretId(id: string): string | undefined {
  return /\/secrets\/[0-9A-Za-z-]{1,127}\/([0-9a-f]{32})$/.exec(id)?.[1];
}

const isoFromSeconds = (value: unknown): string | undefined =>
  typeof value === 'number' && Number.isFinite(value) ? new Date(value * 1000).toISOString() : undefined;

export type VaultSecretSummary = {
  name: string;
  kind: VaultSecretKind;
  enabled: boolean;
  createdAt?: string;
  updatedAt?: string;
  updatedVia?: string;
};

type VaultListItem = {
  id?: unknown;
  attributes?: { enabled?: unknown; created?: unknown; updated?: unknown };
  tags?: Record<string, unknown>;
};

export function summarizeVaultList(items: unknown): VaultSecretSummary[] {
  if (!Array.isArray(items)) return [];
  const result: VaultSecretSummary[] = [];
  for (const raw of items as VaultListItem[]) {
    const name = typeof raw?.id === 'string' ? nameFromSecretId(raw.id) : undefined;
    if (!name) continue;
    const via = raw.tags?.updatedVia;
    result.push({
      name,
      kind: secretKind(name),
      enabled: raw.attributes?.enabled !== false,
      createdAt: isoFromSeconds(raw.attributes?.created),
      updatedAt: isoFromSeconds(raw.attributes?.updated),
      updatedVia: typeof via === 'string' ? via.slice(0, 64) : undefined,
    });
  }
  return result.sort((left, right) => left.name.localeCompare(right.name));
}

export type VaultVersion = { version: string; enabled: boolean; createdAt?: string; updatedAt?: string };

export function summarizeVersions(items: unknown): VaultVersion[] {
  if (!Array.isArray(items)) return [];
  const versions: VaultVersion[] = [];
  for (const raw of items as VaultListItem[]) {
    const version = typeof raw?.id === 'string' ? versionFromSecretId(raw.id) : undefined;
    if (!version) continue;
    versions.push({
      version,
      enabled: raw.attributes?.enabled !== false,
      createdAt: isoFromSeconds(raw.attributes?.created),
      updatedAt: isoFromSeconds(raw.attributes?.updated),
    });
  }
  return versions.sort((left, right) => (right.createdAt ?? '').localeCompare(left.createdAt ?? ''));
}

export type VaultValueView =
  | { kind: 'identifier'; value: string; length: number; fingerprint: string }
  | { kind: 'secret'; lastFour: string; length: number; fingerprint: string };

// A fingerprint lets the Founder compare two values (for example the vault and the provider dashboard) without showing one.
export function fingerprint(value: string): string {
  return `sha256:${createHash('sha256').update(value, 'utf8').digest('hex').slice(0, 8)}`;
}

export function viewValue(name: string, value: string): VaultValueView {
  const common = { length: value.length, fingerprint: fingerprint(value) };
  if (secretKind(name) === 'identifier') return { kind: 'identifier', value, ...common };
  // Short values are not worth a partial echo.
  return { kind: 'secret', lastFour: value.length >= 12 ? value.slice(-4) : '', ...common };
}

type Claims = { auth_time?: unknown; idp?: unknown; acr?: unknown; amr?: unknown };

function claimsOf(token: string): Claims | undefined {
  try {
    const payload = token.split('.')[1];
    return payload ? (JSON.parse(Buffer.from(payload, 'base64url').toString('utf8')) as Claims) : undefined;
  } catch {
    return undefined;
  }
}

// The same freshness the Business Platform asks of a Founder write: a sign-in within five minutes that is either a fresh
// Google sign-in (ADR-060) or a multi-factor one.
export function hasFreshFounderSignIn(
  accessToken: string,
  nowSeconds: number = Math.floor(Date.now() / 1000)
): boolean {
  const claims = claimsOf(accessToken);
  if (!claims || typeof claims.auth_time !== 'number') return false;
  if (claims.auth_time > nowSeconds + 30 || nowSeconds - claims.auth_time > 300) return false;
  if (claims.idp === 'google') return true;
  const amr = Array.isArray(claims.amr) ? claims.amr.map(String) : [];
  const acr = Number(claims.acr);
  return (acr === 2 || acr === 3) && amr.some((method) => ['mfa', 'otp', 'webauthn'].includes(method));
}
