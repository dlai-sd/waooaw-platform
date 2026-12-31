// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C6-05
// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R007
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S01 (flagged experience shell)
// Constitutional basis: C-001, C-059, ADR-051
// Constitutional basis: C-059, C-063, C-101

import { redirect } from 'next/navigation';
import { RelationshipWorkspace } from '@/components/relationships/RelationshipWorkspace';
import { RelationshipPreActivation } from '@/components/relationships/RelationshipPreActivation';
import {
  getContractJourney,
  getRelationship,
  getRelationshipEvaluation,
  getRelationshipTimeline,
  listEmploymentRelationships,
} from '@/lib/api/relationships';
import { getRelationshipWorkspaceViews } from '@/lib/api/relationship-workspace';
import { getEmploymentWorkspace } from '@/lib/api/employment-workspace';
import { getCustomerEngagementProgress } from '@/lib/api/customer-engagement';
import { getProfessionalDisclosure } from '@/lib/api/professionals';
import { getWorkspaceOutputs } from '@/lib/api/native-outputs';
import { nativeEntryAvailable } from '@/lib/native-conversation/outputs';
import { isStopped } from '@/lib/native-conversation/stopped';
import { getServerAccessToken } from '@/lib/server-auth';
import { getRequestI18n } from '@/lib/i18n-server';
import { pageCopy } from '@/lib/page-i18n';
import { getWorkbench } from '@/lib/api/workbench';
import { getOperationFrame } from '@/lib/api/operation';
import { workbenchMessages } from '@/lib/workbench-i18n';
import { CustomerWorkbench } from '@/components/customer-workbench/CustomerWorkbench';
import { HandoffEntry } from '@/components/customer-workbench/HandoffEntry';
import { handoffCopy } from '@/lib/experience/channels/copy';
import { WorkbenchShell } from '@/components/workbench/WorkbenchShell';
import { HireProgress } from '@/components/billing/HireProgress';
import { RelationshipShell } from '@/components/experience/RelationshipShell';
import { experienceCopy } from '@/lib/experience/copy';
import { readExperienceFlags } from '@/lib/experience/flags';
import { ExperienceOutcome } from '@/components/experience/ExperienceOutcome';
import '../../experience.css';

// The states a paid Hire passes through before it is operational, and the skill states that count as chosen.
const hireStates = new Set([
  'CONFIGURING',
  'CONTRACT_PENDING_ACCEPTANCE',
  'CONTRACT_ACCEPTED_PENDING_PAYMENT',
  'ACTIVATION_PENDING',
]);
const enabledSkillStates = new Set(['ACTIVE', 'ENABLED', 'APPROVED']);

type RelationshipPageProps = {
  params: Promise<{ relationshipId: string }>;
  searchParams?: Promise<{ handoff?: string | string[]; surface?: string | string[]; mode?: string | string[] }>;
};

// WC232 WP1: the experience shell (outcome beside the persistent conversation, rights always one tap away) wraps the
// existing page only while WC232_EXPERIENCE_ENABLED is "true". Off (the default) the page below is untouched.
export default async function RelationshipPage(props: RelationshipPageProps) {
  const content = await RelationshipPageContent(props);
  if (!readExperienceFlags().experience) return content;
  const accessToken = await getServerAccessToken();
  if (!accessToken) return content;
  const { relationshipId } = await props.params;
  const [relationship, { locale }] = await Promise.all([
    getRelationship(relationshipId, accessToken),
    getRequestI18n(),
  ]);
  const operational = relationship.state === 'ACTIVE' || relationship.state === 'TRIAL_ACTIVE';
  const { copy, translated } = experienceCopy(locale);
  return (
    <RelationshipShell
      copy={copy}
      translated={translated}
      outcome={
        <>
          {operational ? (
            <ExperienceOutcome
              locale={locale}
              relationshipId={relationshipId}
              stopped={isStopped(relationship.state)}
            />
          ) : null}
          {content}
        </>
      }
      relationshipId={relationshipId}
      stopped={isStopped(relationship.state)}
    />
  );
}

async function RelationshipPageContent({ params, searchParams }: RelationshipPageProps) {
  const accessToken = await getServerAccessToken();
  if (!accessToken) redirect('/login');
  const { relationshipId } = await params;
  const query = await searchParams;
  const handoff = query?.handoff;
  const surface = query?.surface;

  const relationship = await getRelationship(relationshipId, accessToken);
  const operational = relationship.state === 'TRIAL_ACTIVE' || relationship.state === 'ACTIVE';
  const [timeline, evaluation, contractJourney, relationships] = await Promise.all([
    getRelationshipTimeline(relationshipId, accessToken),
    getRelationshipEvaluation(relationshipId, accessToken),
    getContractJourney(relationshipId, accessToken),
    listEmploymentRelationships(accessToken),
  ]);
  // A trial that uses the AI native conversation has one place to describe the business and set goals: the jigsaw workspace.
  // The older evaluation journey and its business form stay for every other relationship.
  const summary = relationships.items.find((item) => item.relationshipId === relationshipId);
  // WC235-R002: an active hire reaches the same native workspace as a trial (one induction whatever the hire timing), under the
  // experience flag. A hire still being set up (contract, funding) keeps the delivered setup page.
  const nativeHire = relationship.state === 'ACTIVE' && readExperienceFlags().experience;
  if (
    nativeHire ||
    (summary?.acquisitionMode === 'TRIAL' && (relationship.state === 'TRIAL_ACTIVE' || isStopped(relationship.state)))
  ) {
    const nativeOutputs = await getWorkspaceOutputs(relationshipId, accessToken);
    if (nativeEntryAvailable(nativeOutputs)) redirect(`/relationships/${encodeURIComponent(relationshipId)}/native`);
  }
  if (!operational) {
    const disclosure =
      relationship.state === 'CONFIGURING' ? await getProfessionalDisclosure(relationship.professionalType) : null;
    const preActivation = (
      <RelationshipPreActivation
        relationship={relationship}
        relationships={relationships.items}
        timeline={timeline}
        evaluation={evaluation}
        contractJourney={contractJourney}
        availableSkills={disclosure?.skills ?? []}
      />
    );
    if (!hireStates.has(relationship.state)) return preActivation;
    const { locale: hireLocale } = await getRequestI18n();
    return (
      <>
        <HireProgress
          agentName={summary?.professionalDisplayName ?? pageCopy(hireLocale).hireYourAgent}
          contractAccepted={contractJourney?.acceptanceState === 'ACCEPTED'}
          locale={hireLocale}
          skillsChosen={(evaluation.skills ?? []).filter((skill) => enabledSkillStates.has(skill.status)).length}
          state={relationship.state}
        />
        {preActivation}
      </>
    );
  }
  const workbench = await getWorkbench(relationshipId, accessToken);
  if (workbench.state === 'available') {
    const { locale } = await getRequestI18n();
    const mode = query?.mode;
    const handoffToken = typeof handoff === 'string' ? handoff : undefined;
    // An old link (a named workbench surface or a handoff) keeps opening the workbench; otherwise an agent that declares
    // its modes opens on its calendar with its mode menu beside it. A handoff is the exception when the agent declares
    // its modes: it is redeemed in the browser, which then opens the calendar at the plan item or the old workbench.
    const surfaceLink = typeof surface === 'string' && typeof mode !== 'string';
    const frame = surfaceLink && !handoffToken ? null : await getOperationFrame(relationshipId, accessToken);
    const today = new Date().toISOString().slice(0, 10);
    if (frame && handoffToken) {
      return (
        <HandoffEntry
          copy={workbenchMessages(locale)}
          frame={frame}
          handoffCopy={handoffCopy(locale).copy}
          initial={workbench.snapshot}
          relationshipId={relationshipId}
          today={today}
          token={handoffToken}
        />
      );
    }
    if (frame) {
      return <CustomerWorkbench initialFrame={frame} relationshipId={relationshipId} today={today} />;
    }
    return (
      <WorkbenchShell
        copy={workbenchMessages(locale)}
        handoffToken={handoffToken}
        initial={workbench.snapshot}
        initialSurface={typeof surface === 'string' ? surface : undefined}
        operationHref={`/relationships/${encodeURIComponent(relationshipId)}`}
        relationshipId={relationshipId}
      />
    );
  }
  const [workspaceViews, employment, engagementProgress, nativeOutputs] = await Promise.all([
    getRelationshipWorkspaceViews(relationshipId, accessToken),
    getEmploymentWorkspace(relationshipId, accessToken),
    getCustomerEngagementProgress(relationshipId, accessToken),
    getWorkspaceOutputs(relationshipId, accessToken),
  ]);
  return (
    <RelationshipWorkspace
      delegatedAutonomy
      relationship={relationship}
      relationships={relationships.items}
      timeline={timeline}
      views={workspaceViews}
      evaluation={evaluation}
      contractJourney={contractJourney}
      employment={employment}
      engagementProgress={engagementProgress}
      nativeEntry={nativeEntryAvailable(nativeOutputs)}
    />
  );
}
