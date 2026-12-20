// Implements: architecture/reference/ux/hybrid-application-shell.md §Entry and Resume Behavior
// Implements: work-contracts/WC-105-auth-ui-runtime-defect-repair.md WC105-R013, WC105-R017
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { redirect } from 'next/navigation';
import { StateView } from '@/components/system/StateView';
import { getIdentitySession } from '@/lib/api/identity';
import { describePortalFailure } from '@/lib/api/portal-failure';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import { getRequestI18n } from '@/lib/i18n-server';
import { landingTarget } from '@/lib/landing-server';
import { getServerAccessToken } from '@/lib/server-auth';

export default async function ApplicationHomePage() {
  const [{ messages }, accessToken] = await Promise.all([getRequestI18n(), getServerAccessToken()]);
  if (!accessToken) redirect('/login');

  const identity = await getIdentitySession(accessToken);
  // A Founder or a staff account lands on its own home; everyone else on the customer start page.
  if (identity.kind === 'registration-required')
    redirect(await landingTarget(accessToken, { registeredCustomer: false }));
  if (identity.kind === 'expired' || identity.kind === 'unauthorized') redirect('/login');
  if (identity.kind === 'step-up' || identity.kind === 'forbidden') {
    return (
      <StateView
        actionHref="/login"
        actionLabel={messages.retrySecureSignIn}
        kind="forbidden"
        title={messages.accessNotPermitted}
        description={messages.accessNotPermittedDescription}
      />
    );
  }
  if (identity.kind === 'unavailable') {
    return (
      <StateView
        actionHref="/home"
        actionLabel={messages.tryAgain}
        kind="error"
        title={messages.globalErrorTitle}
        description={messages.globalErrorDescription}
      />
    );
  }

  const landing = await landingTarget(accessToken, { registeredCustomer: true });
  if (landing !== '/home') redirect(landing);

  let relationships: Awaited<ReturnType<typeof listEmploymentRelationships>>;
  try {
    relationships = await listEmploymentRelationships(accessToken);
  } catch (error) {
    const failure = await describePortalFailure(error, 'HOME');
    return (
      <StateView
        actionHref="/home"
        actionLabel={messages.tryAgain}
        kind="error"
        correlationId={failure.correlationId}
        reasonCode={failure.reasonCode}
        title={messages.globalErrorTitle}
        description={messages.globalErrorDescription}
      />
    );
  }
  redirect(relationships.items.length > 0 ? '/professionals/mine' : '/marketplace');
}
