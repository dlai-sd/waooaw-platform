'use client';

// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R004
// Constitutional basis: C-049 (Honest Limitation), C-063 (Data Minimisation)

import { getCsrfToken } from 'next-auth/react';

type StartOptions = { callbackUrl: string; waooawIntent: string };

const unavailableCode = 'IDENTITY_DEPENDENCY_UNAVAILABLE';

async function startOnce(provider: string, options: StartOptions, authorizationParams?: Record<string, string>) {
  const csrfToken = await getCsrfToken();
  if (!csrfToken) return { retry: true as const };
  const query = authorizationParams ? `?${new URLSearchParams(authorizationParams)}` : '';
  const response = await fetch(`/api/auth/signin/${provider}${query}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ ...options, csrfToken, json: 'true' }),
  });
  const body = (await response.json().catch(() => null)) as { url?: unknown; code?: unknown } | null;
  if (typeof body?.url === 'string') return { url: body.url };
  if (response.status === 503 && body?.code === unavailableCode) return { retry: true as const };
  throw new Error('Sign-in could not start');
}

/**
 * Starts a provider sign-in as next-auth's signIn does, but answers the one transient refusal of the start route
 * (503 IDENTITY_DEPENDENCY_UNAVAILABLE) with a single retry on a fresh csrf token, then throws so the caller shows its error.
 */
export async function startSignIn(
  provider: string,
  options: StartOptions,
  authorizationParams?: Record<string, string>,
  navigate: (url: string) => void = (url) => window.location.assign(url)
): Promise<void> {
  let result = await startOnce(provider, options, authorizationParams);
  if ('retry' in result) result = await startOnce(provider, options, authorizationParams);
  if ('retry' in result) throw new Error('Sign-in could not start');
  navigate(result.url);
}
