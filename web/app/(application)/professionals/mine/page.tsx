// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R006
// Implements: architecture/reference/ux/hybrid-application-shell.md §Navigation Contract
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { ArrowRight, Bot, Store } from 'lucide-react';
import Link from 'next/link';
import type { ReactNode } from 'react';
import { AgentTrialCard } from '@/components/native-conversation/AgentTrialCard';
import { StateView } from '@/components/system/StateView';
import { getRequestI18n } from '@/lib/i18n-server';
import type { CustomerPortalDestinationV1 } from '@/lib/api/generated/models/CustomerPortalDestinationV1';
import { getCustomerProfile, getIdentitySession } from '@/lib/api/identity';
import { describePortalFailure } from '@/lib/api/portal-failure';
import { getWorkspaceOutputs } from '@/lib/api/native-outputs';
import { getNativeTrialFacts } from '@/lib/api/native-trial';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import type { EmploymentRelationshipSummaryV1 } from '@/lib/api/generated/models/EmploymentRelationshipSummaryV1';
import { cardInsightsOf, cardLiveLineOf, cardStagesOf, cardTrialOf } from '@/lib/native-conversation/card-data';
import { type NativeCopy, nativeCopy } from '@/lib/native-conversation/copy';
import type { CardTrial } from '@/components/native-conversation/AgentTrialCard';
import { type OutputsResponse, nativeEntryAvailable } from '@/lib/native-conversation/outputs';
import { logServerFailure } from '@/lib/server-failure';
import {
  commercialStatus,
  endDateLabel,
  setupLabel,
  setupNextStep,
  versionLabel,
  type SetupState,
} from '@/lib/my-agents-wording';
import { getServerAccessToken } from '@/lib/server-auth';
import { MyAgentsSelection } from './MyAgentsSelection';
import { OpenAgentLink } from './OpenAgentLink';
import '../../native-card.css';

function resumeHref(destination: CustomerPortalDestinationV1): string {
  if (destination.relationshipId) return `/relationships/${encodeURIComponent(destination.relationshipId)}`;
  const routes: Partial<Record<CustomerPortalDestinationV1['surface'], string>> = {
    MARKETPLACE: '/marketplace',
    ALERTS: '/alerts',
    BILLING: '/profile',
    PROFILE: '/profile',
    SETTINGS: '/settings',
  };
  return routes[destination.surface] ?? '/home';
}

function SetupNextStep({ goalKnown, state }: { goalKnown: boolean; state: SetupState }) {
  const step = setupNextStep(state, goalKnown);
  if (!step) return null;
  return (
    <>
      <br />
      {step}
    </>
  );
}

type NativeEntry = { outputs: OutputsResponse; trial?: CardTrial };

function NativeTrialCard({
  businessName,
  copy,
  entry,
  item,
  locale,
}: {
  businessName?: string;
  copy: NativeCopy;
  entry: NativeEntry;
  item: EmploymentRelationshipSummaryV1;
  locale: string;
}) {
  const { tabs } = entry.outputs;
  const { trial } = entry;
  const phase = tabs.induct.state !== 'APPROVED' ? 1 : tabs.goals.state !== 'CONFIRMED' ? 2 : 3;
  return (
    <AgentTrialCard
      businessName={businessName}
      copy={copy}
      heading={item.professionalDisplayName}
      insights={cardInsightsOf(entry.outputs.outputs)}
      liveLine={cardLiveLineOf(entry.outputs.sources, copy, locale)}
      locale={locale}
      phase={phase}
      stages={cardStagesOf(entry.outputs.outputs, copy)}
      trial={trial}
    >
      <Link className="primary-link" href={`/relationships/${encodeURIComponent(item.relationshipId)}/native`}>
        {copy.cardOpen}
      </Link>
    </AgentTrialCard>
  );
}

// The account's own organisation name is the business on the sphere; when it cannot be read the card shows its neutral label.
async function businessNameOf(accessToken: string): Promise<string | undefined> {
  try {
    return (await getCustomerProfile(accessToken)).organizationDisplayName || undefined;
  } catch (error) {
    logServerFailure('web.my_agents.business_name_failed', error);
    return undefined;
  }
}

// The card has the whole row; the delivered facts of the relationship stay below it, in a panel of their own.
function LegacyPanel({ children, framed }: { children: ReactNode; framed: boolean }) {
  return framed ? <div className="nt-legacy">{children}</div> : <>{children}</>;
}

function EmptyMyAgentsWorkspace() {
  return (
    <section className="agent-empty-primary" aria-labelledby="my-agents-empty-title">
      <Store aria-hidden="true" size={36} />
      <p className="eyebrow">Build your AI team</p>
      <h1 id="my-agents-empty-title">Hire or try a WAOOAW AI Agent now.</h1>
      <p>
        Browse available professionals, compare their scope and terms, and begin registration only when you choose Trial
        or Hire.
      </p>
      <Link className="primary-link" href="/marketplace">
        Browse Marketplace <ArrowRight aria-hidden="true" size={18} />
      </Link>
    </section>
  );
}

export default async function MyProfessionalsPage() {
  const [{ locale, messages }, accessToken] = await Promise.all([getRequestI18n(), getServerAccessToken()]);
  if (!accessToken)
    return (
      <StateView
        actionHref="/login"
        actionLabel="Sign in"
        kind="error"
        title="My Agents unavailable"
        description="Sign in again to view your employed professionals."
      />
    );
  try {
    const identity = await getIdentitySession(accessToken);
    if (identity.kind === 'registration-required') return <EmptyMyAgentsWorkspace />;
    if (identity.kind !== 'ready') throw new Error('Customer identity is unavailable.');
    const page = await listEmploymentRelationships(accessToken);
    if (!page.items.length) return <EmptyMyAgentsWorkspace />;
    // WC220-R064: a trial of an agent that declares the puzzle, with the Founder switch on, shows the frozen card.
    const copy = nativeCopy(locale);
    const businessName = page.items.some((item) => item.acquisitionMode === 'TRIAL')
      ? await businessNameOf(accessToken)
      : undefined;
    const native = await Promise.all(
      page.items.map(async (item) => {
        if (item.acquisitionMode !== 'TRIAL') return null;
        const outputs = await getWorkspaceOutputs(item.relationshipId, accessToken);
        if (!outputs || !nativeEntryAvailable(outputs)) return null;
        // The days left and the end date are the Business Platform's own answer; nothing is computed here.
        const facts = await getNativeTrialFacts(item.relationshipId, accessToken, false);
        return { outputs, trial: cardTrialOf(facts.status) };
      })
    );
    return (
      <section className="portal-page" aria-labelledby="my-experts-title">
        <header className="portal-heading">
          <p className="eyebrow">Your team</p>
          <h1 id="my-experts-title">{messages.myExperts}</h1>
          <p>Review setup, current work, evidence and the next decision for each agent.</p>
        </header>
        <MyAgentsSelection />
        <ul className="agent-dashboard">
          {page.items.map((item, index) => (
            <li
              className={native[index] ? 'nt-offer-item' : undefined}
              data-relationship-id={item.relationshipId}
              key={item.relationshipId}
              tabIndex={-1}
            >
              {native[index] ? (
                <NativeTrialCard
                  businessName={businessName}
                  copy={copy}
                  entry={native[index]}
                  item={item}
                  locale={locale}
                />
              ) : null}
              <LegacyPanel framed={Boolean(native[index])}>
                {item.endsAt ? (
                  <p className="agent-end-date">{endDateLabel(item.endsAt, item.endsKind, new Date())}</p>
                ) : null}
                <div className="portal-item-heading">
                  <Bot aria-hidden="true" size={22} />
                  <h2>{item.professionalDisplayName}</h2>
                  <span className="status-label">
                    {commercialStatus(item.commercialState, item.commercialStateUntil) ??
                      (item.trialStatus ?? item.lifecycleState).replaceAll('_', ' ')}
                  </span>
                </div>
                <p className="agent-mode" data-mode={item.acquisitionMode ?? 'UNKNOWN'}>
                  <span>Engagement mode</span>
                  <strong>{item.acquisitionMode ? `${item.acquisitionMode} MODE` : 'MODE NOT RECORDED'}</strong>
                </p>
                {versionLabel(item.professionalVersion) ? (
                  <p className="agent-version">{versionLabel(item.professionalVersion)}</p>
                ) : null}
                <dl className="agent-facts">
                  <div>
                    <dt>Setup</dt>
                    <dd>
                      {setupLabel(item.configurationState, item.enabledSkillCount)}
                      <SetupNextStep goalKnown={Boolean(item.currentGoalSummary)} state={item.configurationState} />
                    </dd>
                  </div>
                  <div>
                    <dt>Skills</dt>
                    <dd>
                      {item.enabledSkillCount + item.pendingSkillCount === 0
                        ? 'Skills are added as you set up your first goal.'
                        : `${item.enabledSkillCount} enabled · ${item.pendingSkillCount} pending`}
                    </dd>
                  </div>
                  <div>
                    <dt>Goal</dt>
                    <dd>
                      {item.currentGoalSummary ??
                        'No goal yet. Open the conversation and tell your agent what you want.'}
                    </dd>
                  </div>
                  <div>
                    <dt>Work</dt>
                    <dd data-live={item.currentWorkSummary ? 'true' : undefined}>
                      {item.currentWorkSummary ?? 'No current work reported.'}
                    </dd>
                  </div>
                  <div>
                    <dt>Performance</dt>
                    <dd>{item.performanceSummary}</dd>
                  </div>
                  <div>
                    <dt>Billing</dt>
                    <dd>{item.billingSummary}</dd>
                  </div>
                </dl>
                {item.blockerSummary ? <p className="portal-error">{item.blockerSummary}</p> : null}
                <footer>
                  <span>
                    {item.availabilityState.replaceAll('_', ' ')} · confirmed{' '}
                    {new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeStyle: 'short' }).format(
                      item.lastAuthoritativelyConfirmedAt
                    )}
                  </span>
                  <OpenAgentLink href={resumeHref(item.resumeTarget)} label={item.nextActionLabel} />
                </footer>
              </LegacyPanel>
            </li>
          ))}
        </ul>
      </section>
    );
  } catch (error) {
    const failure = await describePortalFailure(error, 'MY_AGENTS');
    return (
      <StateView
        actionHref="/home"
        actionLabel={messages.returnHome}
        back
        correlationId={failure.correlationId}
        kind="error"
        reasonCode={failure.reasonCode}
        title="My Agents unavailable"
        description="Your authoritative relationship list could not be retrieved."
      />
    );
  }
}
