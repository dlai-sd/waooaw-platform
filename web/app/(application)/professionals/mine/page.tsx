// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R006
// Implements: architecture/reference/ux/hybrid-application-shell.md §Navigation Contract
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { ArrowRight, Bot, Store } from 'lucide-react';
import Link from 'next/link';
import { AgentTrialCard } from '@/components/native-conversation/AgentTrialCard';
import { StateView } from '@/components/system/StateView';
import { getRequestI18n } from '@/lib/i18n-server';
import type { CustomerPortalDestinationV1 } from '@/lib/api/generated/models/CustomerPortalDestinationV1';
import { getIdentitySession } from '@/lib/api/identity';
import { describePortalFailure } from '@/lib/api/portal-failure';
import { listAgentPackages } from '@/lib/api/native-packages';
import { getWorkspaceOutputs } from '@/lib/api/native-outputs';
import { getNativeTrialFacts } from '@/lib/api/native-trial';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import type { EmploymentRelationshipSummaryV1 } from '@/lib/api/generated/models/EmploymentRelationshipSummaryV1';
import { type NativeCopy, nativeCopy } from '@/lib/native-conversation/copy';
import type { CardPackage } from '@/lib/native-conversation/packages';
import type { CardTrial } from '@/components/native-conversation/AgentTrialCard';
import { type OutputsResponse, nativeEntryAvailable } from '@/lib/native-conversation/outputs';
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

type NativeEntry = { outputs: OutputsResponse; packages: CardPackage[]; trial?: CardTrial };

function NativeTrialCard({
  copy,
  entry,
  item,
  locale,
}: {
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
      businessName={item.professionalDisplayName}
      copy={copy}
      heading={item.professionalDisplayName}
      locale={locale}
      packages={entry.packages}
      phase={phase}
      stages={[]}
      trial={trial}
    >
      <Link className="primary-link" href={`/relationships/${encodeURIComponent(item.relationshipId)}/native`}>
        {copy.cardOpen}
      </Link>
    </AgentTrialCard>
  );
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
    const native = await Promise.all(
      page.items.map(async (item) => {
        if (item.acquisitionMode !== 'TRIAL') return null;
        const outputs = await getWorkspaceOutputs(item.relationshipId, accessToken);
        if (!outputs || !nativeEntryAvailable(outputs)) return null;
        const [packages, facts] = await Promise.all([
          item.professionalVersion
            ? listAgentPackages(accessToken, item.professionalType, item.professionalVersion)
            : Promise.resolve([]),
          // The days left and the end date are the Business Platform's own answer; nothing is computed here.
          getNativeTrialFacts(item.relationshipId, accessToken, false),
        ]);
        const status = facts.status;
        const trial: CardTrial | undefined =
          status && status.status === 'ACTIVE' && status.billingReadable && status.daysLeft !== null
            ? { daysLeft: status.daysLeft, endsOn: status.endsOn || undefined }
            : undefined;
        return { outputs, packages, trial };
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
            <li data-relationship-id={item.relationshipId} key={item.relationshipId} tabIndex={-1}>
              {item.endsAt ? (
                <p className="agent-end-date">{endDateLabel(item.endsAt, item.endsKind, new Date())}</p>
              ) : null}
              {native[index] ? (
                <NativeTrialCard copy={copy} entry={native[index]} item={item} locale={locale} />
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
                    {item.currentGoalSummary ?? 'No goal yet. Open the conversation and tell your agent what you want.'}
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
