// Implements: work-contracts/WC-083-route-backed-auth-dialog.md §Milestone 1
// Implements: work-contracts/WC-105-auth-ui-runtime-defect-repair.md WC105-R002
// Implements: work-contracts/WC-107-requirements.yaml WC107-R001, WC107-R008
// Implements: work-contracts/WC-119-auth-session-account-switch-recovery.md WC119-R001
// Implements: architecture/reference/ux/wc-105-authentication-flow-defect-remediation-plan.md AUTH-UI-03
// Constitutional basis: C-059 (Implementation Traceability)

import { AuthBrand } from '@/components/auth/AuthBrand';
import { ProviderCommands } from '@/components/auth/ProviderCommands';
import { SignInCommand } from '@/components/auth/SignInCommand';
import { getIdentitySession, listIdentityProviders } from '@/lib/api/identity';
import { landingTarget } from '@/lib/landing-server';
import { safeReturnTarget } from '@/lib/safe-return';
import { getServerAccessToken } from '@/lib/server-auth';
import { syntheticSignInEnabled } from '@/lib/synthetic-sign-in';
import Link from 'next/link';
import { redirect } from 'next/navigation';

export async function LoginView({ searchParams }: { searchParams?: Promise<{ returnTo?: string | string[] }> }) {
  const resolvedSearchParams = await searchParams;
  const returnTo = safeReturnTarget(resolvedSearchParams?.returnTo);
  const callbackUrl = `/login?returnTo=${encodeURIComponent(returnTo)}`;
  const accessToken = await getServerAccessToken();
  let recovery: { code: string; correlationId?: string } | undefined;
  if (accessToken) {
    const identity = await getIdentitySession(accessToken);
    if (identity.kind === 'ready')
      redirect(await landingTarget(accessToken, { registeredCustomer: true, requested: returnTo }));
    if (identity.kind === 'registration-required')
      redirect(await landingTarget(accessToken, { registeredCustomer: false }));
    if (identity.kind === 'forbidden') recovery = { code: identity.code, correlationId: identity.correlationId };
    if (identity.kind === 'step-up') {
      recovery = { code: 'IDENTITY_STEP_UP_REQUIRED', correlationId: identity.correlationId };
    }
  }
  const providers = await listIdentityProviders();
  return (
    <section className="auth-view auth-entry-view">
      <AuthBrand subtitle={recovery ? 'Sign in again to continue safely.' : 'Welcome back.'} title="Log in to WAOOAW" />
      {recovery ? (
        <div className="identity-status" data-reason-code={recovery.code} role="alert">
          <p>We couldn&apos;t continue with the current session. Choose your account and try again.</p>
          {recovery.correlationId ? <span>Reference: {recovery.correlationId}</span> : null}
        </div>
      ) : null}
      <div aria-hidden="true" className="auth-provider-status auth-provider-status-ready" />
      <ProviderCommands
        callbackUrl={callbackUrl}
        intent="login"
        providers={providers}
        resetSessionBeforeLaunch={recovery !== undefined}
      />
      {syntheticSignInEnabled() ? (
        <div className="synthetic-sign-in">
          <SignInCommand callbackUrl={callbackUrl} intent="SYNTHETIC_LOGIN" label="Synthetic Customer Sign-in" />
        </div>
      ) : null}
      <p className="auth-switch">
        Don&apos;t have an account? <Link href={`/register?returnTo=${encodeURIComponent(returnTo)}`}>Register</Link>
      </p>
    </section>
  );
}
