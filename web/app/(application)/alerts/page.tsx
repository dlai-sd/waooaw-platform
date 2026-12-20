// Implements: work-contracts/WC-084-auth-readiness-and-customer-portal-plan.md §8.7 Alerts
// Implements: work-contracts/WC-171-agent-navigation-alerts-and-oversight.md WC171-R007
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Constitutional basis: C-059, C-063, C-101

import { AlertInbox } from '@/components/portal/AlertInbox';
import { FounderAlertsView } from '@/components/founder/FounderAlertsView';
import { StateView } from '@/components/system/StateView';
import { getRequestI18n } from '@/lib/i18n-server';
import { getIdentitySession } from '@/lib/api/identity';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import { pageCopy } from '@/lib/page-i18n';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { portalMessages } from '@/lib/portal-i18n';
import { getServerAccessToken } from '@/lib/server-auth';
import { logServerFailure } from '@/lib/server-failure';

export default async function AlertsPage() {
  const { locale, messages } = await getRequestI18n();
  const text = pageCopy(locale);
  const accessToken = await getServerAccessToken();
  if (!accessToken) {
    return (
      <StateView
        actionHref="/login"
        actionLabel={text.signIn}
        kind="error"
        title={text.alertsUnavailable}
        description={text.alertsSignInAgain}
      />
    );
  }

  try {
    const identity = await getIdentitySession(accessToken);
    // A Founder, or a staff account that is not a customer, has alerts of its own: what waits for a decision and what the
    // platform is stuck on. The customer text about trying or hiring an agent is never shown to them.
    const access = await resolvePlatformAccess(accessToken);
    if (access.founder || (access.administrator && identity.kind === 'registration-required')) {
      // Loaded only here: customers never need the Founder loaders, and they pull in server-only modules.
      const { loadFounderAlertData } = await import('@/lib/founder-overview-server');
      return (
        <FounderAlertsView
          founder={access.founder}
          overview={await loadFounderAlertData(accessToken, access.founder)}
        />
      );
    }
    if (identity.kind === 'registration-required') {
      return (
        <StateView
          actionHref="/marketplace"
          actionLabel={text.browseMarketplace}
          kind="empty"
          title={text.alertsNoneTitle}
          description={text.alertsNoneBody}
        />
      );
    }
    if (identity.kind !== 'ready') throw new Error('Customer identity is unavailable.');
    // One inbox across agents; the agent filter lists only the agents this customer actually has.
    const relationships = await listEmploymentRelationships(accessToken);
    const agents = relationships.items.map((item) => ({
      id: item.relationshipId,
      name: item.professionalDisplayName ?? item.professionalType,
    }));
    return (
      <section className="portal-page" aria-labelledby="alerts-title">
        <header className="portal-heading">
          <p className="eyebrow">{text.alertsEyebrow}</p>
          <h1 id="alerts-title">{portalMessages[locale].alerts}</h1>
          <p>{text.alertsIntro}</p>
        </header>
        <AlertInbox agents={agents} locale={locale} showControls />
      </section>
    );
  } catch (error) {
    logServerFailure('web.portal.alerts.request_failed', error);
    return (
      <StateView
        actionHref="/home"
        actionLabel={messages.returnHome}
        back
        kind="error"
        title={text.alertsUnavailable}
        description={text.alertsFailedBody}
      />
    );
  }
}
