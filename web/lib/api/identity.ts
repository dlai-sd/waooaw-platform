import 'server-only';
import { correlateFailureBody, readServerResponse, logServerFailure } from '@/lib/server-failure';

// Implements: architecture/reference/components/identity-boundary.md §7 Canonical Public API
// Implements: work-contracts/WC-105-auth-ui-runtime-defect-repair.md WC105-R013, WC105-R017
// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R004
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-026 (Tenant Isolation), C-059 (Implementation Traceability), C-063 (Data Minimisation), C-001

import { randomUUID } from 'node:crypto';
import { cache } from 'react';
import { IdentityApi } from '@/lib/api/generated/apis/IdentityApi';
import type { IdentityProvider } from '@/lib/api/generated/models/IdentityProvider';
import type { IdentitySession } from '@/lib/api/generated/models/IdentitySession';
import type { CustomerLoginMethodCollectionV1 } from '@/lib/api/generated/models/CustomerLoginMethodCollectionV1';
import type { CustomerProfileV1 } from '@/lib/api/generated/models/CustomerProfileV1';
import type { CustomerSettingsV1 } from '@/lib/api/generated/models/CustomerSettingsV1';
import type { WorkspaceLayoutPreferencesV1 } from '@/lib/api/generated/models/WorkspaceLayoutPreferencesV1';
import { Configuration, ResponseError } from '@/lib/api/generated/runtime';
import { installViewAsFetch } from '@/lib/view-as-server';

// Every customer page reads its identity first, so this is where the Founder's view of a customer is wired into the server's calls to
// the Business Platform (once per process; WC222-R002).
installViewAsFetch();

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';

export function createIdentityApi(accessToken: string): IdentityApi {
  return new IdentityApi(new Configuration({ basePath: businessPlatformUrl, accessToken }));
}

export type IdentitySessionResult =
  | { kind: 'ready'; session: IdentitySession }
  | { kind: 'registration-required' }
  | { kind: 'expired' }
  | { kind: 'step-up'; correlationId?: string }
  | { kind: 'forbidden'; code: string; correlationId?: string }
  | { kind: 'unauthorized' }
  | { kind: 'unavailable'; correlationId?: string };

type IdentityProblem = { code?: unknown; correlationId?: unknown };

async function readIdentityProblem(response: Response): Promise<IdentityProblem | undefined> {
  if (typeof response.clone !== 'function') return undefined;
  return (await readServerResponse(response.clone(), 'web.api.identity.response_invalid', undefined)) as
    | IdentityProblem
    | undefined;
}

async function loadIdentitySession(accessToken: string): Promise<IdentitySessionResult> {
  try {
    const session = await createIdentityApi(accessToken).getIdentitySession({
      cache: 'no-store',
    });
    return session.expiresAt.getTime() > Date.now() ? { kind: 'ready', session } : { kind: 'expired' };
  } catch (error) {
    if (error instanceof ResponseError) {
      if (error.response.status === 401) return { kind: 'unauthorized' };
      const problem = await readIdentityProblem(error.response);
      const correlationId = typeof problem?.correlationId === 'string' ? problem.correlationId : undefined;
      if (error.response.status === 403) {
        if (problem?.code === 'IDENTITY_STEP_UP_REQUIRED') {
          return {
            kind: 'step-up',
            ...(correlationId ? { correlationId } : {}),
          };
        }
        return {
          kind: 'forbidden',
          code: typeof problem?.code === 'string' ? problem.code : 'IDENTITY_ACTION_DENIED',
          ...(correlationId ? { correlationId } : {}),
        };
      }
      if (error.response.status === 409) {
        if (problem?.code === 'REGISTRATION_REQUIRED') return { kind: 'registration-required' };
      }
    }
    return {
      kind: 'unavailable',
      correlationId: logServerFailure('web.identity.session_load_failed', error),
    };
  }
}

export const getIdentitySession = cache(loadIdentitySession);

export async function getCustomerProfile(accessToken: string): Promise<CustomerProfileV1> {
  return createIdentityApi(accessToken).getCustomerProfile({
    cache: 'no-store',
  });
}

export async function getCustomerSettings(accessToken: string): Promise<CustomerSettingsV1> {
  return createIdentityApi(accessToken).getCustomerSettings({
    cache: 'no-store',
  });
}

export async function getWorkspaceLayoutPreferences(accessToken: string): Promise<WorkspaceLayoutPreferencesV1> {
  return createIdentityApi(accessToken).getWorkspaceLayoutPreferences({
    cache: 'no-store',
  });
}

// Replaces only the conversation width and carries every other current preference forward unchanged.
export async function replaceConversationWidthPercent(
  accessToken: string,
  conversationWidthPercent: number
): Promise<WorkspaceLayoutPreferencesV1> {
  const api = createIdentityApi(accessToken);
  const current = await api.getWorkspaceLayoutPreferences({ cache: 'no-store' });
  return api.replaceWorkspaceLayoutPreferences(
    {
      idempotencyKey: randomUUID(),
      replaceWorkspaceLayoutPreferencesRequestV1: {
        expectedVersion: current.preferenceVersion,
        navigationVisibility: current.navigationVisibility,
        progressVisibility: current.progressVisibility,
        reduceMotion: current.reduceMotion,
        conversationWidthPercent,
      },
    },
    { cache: 'no-store' }
  );
}

// The look and layout a person keeps on the account. It belongs to the signed-in person, not to a customer workspace.
const appearancePath = '/api/v1/identity/settings/appearance';

async function appearanceCall(accessToken: string, init: RequestInit): Promise<string> {
  const response = await fetch(`${businessPlatformUrl}${appearancePath}`, {
    ...init,
    cache: 'no-store',
    headers: { Authorization: `Bearer ${accessToken}`, 'Content-Type': 'application/json' },
  });
  if (!response.ok) throw new ResponseError(response, 'Appearance request failed');
  const body = (await response.json()) as { appearance?: unknown };
  return typeof body.appearance === 'string' ? body.appearance : '';
}

export function getPortalAppearance(accessToken: string): Promise<string> {
  return appearanceCall(accessToken, { method: 'GET' });
}

export function replacePortalAppearance(accessToken: string, appearance: string): Promise<string> {
  return appearanceCall(accessToken, { method: 'PUT', body: JSON.stringify({ schemaVersion: '1', appearance }) });
}

export async function listCustomerLoginMethods(accessToken: string): Promise<CustomerLoginMethodCollectionV1> {
  return createIdentityApi(accessToken).listCustomerLoginMethods({
    cache: 'no-store',
  });
}

const unavailableProviders: IdentityProvider[] = [
  {
    id: 'GOOGLE',
    displayName: 'Google',
    authenticationPath: 'GOOGLE',
    availability: 'UNAVAILABLE',
    unavailableReason: 'TEMPORARILY_UNAVAILABLE',
  },
  {
    id: 'FACEBOOK',
    displayName: 'Facebook',
    authenticationPath: 'META',
    availability: 'UNAVAILABLE',
    unavailableReason: 'TEMPORARILY_UNAVAILABLE',
  },
  {
    id: 'APPLE',
    displayName: 'Apple',
    authenticationPath: 'APPLE',
    availability: 'UNAVAILABLE',
    unavailableReason: 'TEMPORARILY_UNAVAILABLE',
  },
  {
    id: 'EMAIL',
    displayName: 'Email',
    authenticationPath: 'CREDENTIAL',
    availability: 'UNAVAILABLE',
    unavailableReason: 'TEMPORARILY_UNAVAILABLE',
  },
];

export async function listIdentityProviders(): Promise<IdentityProvider[]> {
  const api = new IdentityApi(new Configuration({ basePath: businessPlatformUrl }));
  for (let attempt = 1; attempt <= 2; attempt += 1) {
    try {
      const signal = typeof AbortSignal.timeout === 'function' ? AbortSignal.timeout(12_000) : undefined;
      return (
        await api.listIdentityProviders({
          cache: 'no-store',
          ...(signal ? { signal } : {}),
        })
      ).providers;
    } catch (error) {
      logServerFailure('web.identity.providers_load_failed', error);
    }
  }
  return unavailableProviders;
}

export async function identityProblem(error: unknown): Promise<{ status: number; body: unknown }> {
  const correlationId = logServerFailure('web.identity.request_failed', error);
  if (error instanceof ResponseError) {
    const body = await readServerResponse(error.response, 'web.api.identity.response_invalid', undefined);
    return {
      status: error.response.status,
      body:
        error.response.status >= 500
          ? correlateFailureBody(
              body ?? {
                code: 'IDENTITY_DEPENDENCY_UNAVAILABLE',
                title: 'Identity request could not be completed.',
              },
              correlationId
            )
          : (body ?? {
              code: 'IDENTITY_DEPENDENCY_UNAVAILABLE',
              title: 'Identity request could not be completed.',
            }),
    };
  }
  return {
    status: 503,
    body: {
      code: 'IDENTITY_DEPENDENCY_UNAVAILABLE',
      title: 'Identity request could not be completed.',
      correlationId,
    },
  };
}
