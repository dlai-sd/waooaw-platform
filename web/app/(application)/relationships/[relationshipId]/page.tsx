// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C6-05
// Constitutional basis: C-001, C-059, ADR-051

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
import { getServerAccessToken } from '@/lib/server-auth';
import { getRequestI18n } from '@/lib/i18n-server';
import { getWorkbench } from '@/lib/api/workbench';
import { getOperationFrame } from '@/lib/api/operation';
import type { ModeId } from '@/lib/agent-operation';
import { operationMessages } from '@/lib/operation-i18n';
import { workbenchMessages } from '@/lib/workbench-i18n';
import { OperationWorkspace } from '@/components/operation/OperationWorkspace';
import { WorkbenchShell } from '@/components/workbench/WorkbenchShell';
import { HireProgress } from '@/components/billing/HireProgress';

// The states a paid Hire passes through before it is operational, and the skill states that count as chosen.
const hireStates = new Set([
  'CONFIGURING',
  'CONTRACT_PENDING_ACCEPTANCE',
  'CONTRACT_ACCEPTED_PENDING_PAYMENT',
  'ACTIVATION_PENDING',
]);
const enabledSkillStates = new Set(['ACTIVE', 'ENABLED', 'APPROVED']);

export default async function RelationshipPage({
  params,
  searchParams,
}: {
  params: Promise<{ relationshipId: string }>;
  searchParams?: Promise<{ handoff?: string | string[]; surface?: string | string[]; mode?: string | string[] }>;
}) {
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
    const summary = relationships.items.find((item) => item.relationshipId === relationshipId);
    return (
      <>
        <HireProgress
          agentName={summary?.professionalDisplayName ?? 'your agent'}
          contractAccepted={contractJourney?.acceptanceState === 'ACCEPTED'}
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
    // An old link (a named workbench surface or a handoff) keeps opening the workbench; otherwise an agent that declares
    // its modes opens on its calendar with its mode menu beside it.
    const legacyLink = (typeof surface === 'string' && typeof mode !== 'string') || typeof handoff === 'string';
    const frame = legacyLink ? null : await getOperationFrame(relationshipId, accessToken);
    if (frame) {
      return (
        <OperationWorkspace
          copy={operationMessages(locale)}
          initialFrame={frame}
          initialMode={
            typeof mode === 'string' && ['INDUCT', 'GOALS', 'OPERATIONS'].includes(mode) ? (mode as ModeId) : null
          }
          initialSurface={typeof surface === 'string' ? surface : null}
          relationshipId={relationshipId}
          today={new Date().toISOString().slice(0, 10)}
          workbenchHref={`/relationships/${encodeURIComponent(relationshipId)}?surface=overview`}
        />
      );
    }
    return (
      <WorkbenchShell
        copy={workbenchMessages(locale)}
        handoffToken={typeof handoff === 'string' ? handoff : undefined}
        initial={workbench.snapshot}
        initialSurface={typeof surface === 'string' ? surface : undefined}
        operationHref={`/relationships/${encodeURIComponent(relationshipId)}`}
        relationshipId={relationshipId}
      />
    );
  }
  const [workspaceViews, employment, engagementProgress] = await Promise.all([
    getRelationshipWorkspaceViews(relationshipId, accessToken),
    getEmploymentWorkspace(relationshipId, accessToken),
    getCustomerEngagementProgress(relationshipId, accessToken),
  ]);
  return (
    <RelationshipWorkspace
      relationship={relationship}
      relationships={relationships.items}
      timeline={timeline}
      views={workspaceViews}
      evaluation={evaluation}
      contractJourney={contractJourney}
      employment={employment}
      engagementProgress={engagementProgress}
    />
  );
}
