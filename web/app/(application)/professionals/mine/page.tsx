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
import { siteConfig } from '@/config/site';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { customerWord, isStopped, withoutCodes } from '@/lib/native-conversation/stopped';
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
  stopped,
}: {
  businessName?: string;
  copy: NativeCopy;
  entry: NativeEntry;
  item: EmploymentRelationshipSummaryV1;
  locale: string;
  stopped: boolean;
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
      stopped={stopped}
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

// A trial that uses the native card has one surface: the card. The older summary (setup, skills, goal, work, performance, billing)
// repeats it in other words, so it is drawn only for every other relationship.
function LegacyPanel({ children, hidden }: { children: ReactNode; hidden: boolean }) {
  return hidden ? null : <>{children}</>;
}

function EmptyMyAgentsWorkspace({ copy, founder }: { copy: NativeCopy; founder: boolean }) {
  // A Founder or staff account has no customer account to register: the page says so and leads back to the Founder pages.
  if (founder)
    return (
      <section className="agent-empty-primary" aria-labelledby="my-agents-empty-title">
        <Store aria-hidden="true" size={36} />
        <h1 id="my-agents-empty-title">{copy.founderLine}</h1>
        <Link className="primary-link" href="/founder">
          {copy.founderLink} <ArrowRight aria-hidden="true" size={18} />
        </Link>
      </section>
    );
  return (
    <section className="agent-empty-primary" aria-labelledby="my-agents-empty-title">
      <Store aria-hidden="true" size={36} />
      <p className="eyebrow">{copy.emptyEyebrow}</p>
      <h1 id="my-agents-empty-title">{copy.emptyTitle}</h1>
      <p>{copy.emptyBody}</p>
      <Link className="primary-link" href="/marketplace">
        {copy.emptyCta} <ArrowRight aria-hidden="true" size={18} />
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
    // WC220-R064: a trial of an agent that declares the puzzle, with the Founder switch on, shows the frozen card.
    const copy = nativeCopy(locale);
    const identity = await getIdentitySession(accessToken);
    if (identity.kind === 'registration-required')
      return <EmptyMyAgentsWorkspace copy={copy} founder={(await resolvePlatformAccess(accessToken)).administrator} />;
    if (identity.kind !== 'ready') throw new Error('Customer identity is unavailable.');
    const page = await listEmploymentRelationships(accessToken);
    if (!page.items.length) return <EmptyMyAgentsWorkspace copy={copy} founder={false} />;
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
                <>
                  <NativeTrialCard
                    businessName={businessName}
                    copy={copy}
                    entry={native[index]}
                    item={item}
                    locale={locale}
                    stopped={isStopped(item.lifecycleState) || isStopped(item.availabilityState)}
                  />
                  {item.blockerSummary ? (
                    <p className="portal-error">{withoutCodes(item.blockerSummary, copy)}</p>
                  ) : null}
                </>
              ) : null}
              <LegacyPanel hidden={Boolean(native[index])}>
                {item.endsAt ? (
                  <p className="agent-end-date">{endDateLabel(item.endsAt, item.endsKind, new Date())}</p>
                ) : null}
                <div className="portal-item-heading">
                  <Bot aria-hidden="true" size={22} />
                  <h2>{item.professionalDisplayName}</h2>
                  <span className="status-label">
                    {commercialStatus(item.commercialState, item.commercialStateUntil) ??
                      customerWord(item.trialStatus ?? item.lifecycleState, copy)}
                  </span>
                </div>
                {isStopped(item.lifecycleState) || isStopped(item.availabilityState) ? (
                  <output className="portal-error">
                    {copy.stoppedLine} <a href={`mailto:${siteConfig.contactEmail}`}>{copy.stoppedAsk}</a>
                  </output>
                ) : null}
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
                {item.blockerSummary ? <p className="portal-error">{withoutCodes(item.blockerSummary, copy)}</p> : null}
                <footer>
                  <span>
                    {customerWord(item.availabilityState, copy)} · confirmed{' '}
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
