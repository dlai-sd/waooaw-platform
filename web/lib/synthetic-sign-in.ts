import { AsyncLocalStorage } from 'node:async_hooks';

// Implements: work-contracts/WC-234-demo-synthetic-customer-sign-in.md WC234-R001..R006
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

export const syntheticIntent = 'SYNTHETIC_LOGIN';
const syntheticEmailDomain = '@synthetic.waooaw.test';
const syntheticUsernamePrefix = 'acc-';

const callbackScope = new AsyncLocalStorage<{ syntheticOnly: true }>();

// Fails closed: an absent or malformed environment is not Demo.
export function syntheticSignInEnabled(environment: string | undefined = process.env.WAOOAW_ENVIRONMENT): boolean {
  return environment?.trim().toLowerCase() === 'demo';
}

// The provisioner mints every synthetic customer with a reserved .test address and an acc- username.
export function isSyntheticIdentity(profile: unknown): boolean {
  if (!profile || typeof profile !== 'object') return false;
  const { email, preferred_username: username } = profile as Record<string, unknown>;
  return (
    typeof email === 'string' &&
    email.toLowerCase().endsWith(syntheticEmailDomain) &&
    typeof username === 'string' &&
    username.toLowerCase().startsWith(syntheticUsernamePrefix)
  );
}

export function runSyntheticOnly<T>(work: () => Promise<T>): Promise<T> {
  return callbackScope.run({ syntheticOnly: true }, work);
}

// Called from the NextAuth signIn callback: false stops the session from being issued.
export function syntheticSignInAllowed(profile: unknown): boolean {
  if (!callbackScope.getStore()?.syntheticOnly) return true;
  return syntheticSignInEnabled() && isSyntheticIdentity(profile);
}
