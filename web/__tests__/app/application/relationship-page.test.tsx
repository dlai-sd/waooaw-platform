// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C6-05
// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R007
// Constitutional basis: C-001, C-059, C-063, ADR-051

import { render, screen } from '@testing-library/react';
import RelationshipPage from '@/app/(application)/relationships/[relationshipId]/page';
import { getEmploymentWorkspace } from '@/lib/api/employment-workspace';
import { getCustomerEngagementProgress } from '@/lib/api/customer-engagement';
import { getProfessionalDisclosure } from '@/lib/api/professionals';
import { getWorkspaceOutputs } from '@/lib/api/native-outputs';
import { getRelationshipWorkspaceViews } from '@/lib/api/relationship-workspace';
import {
  getContractJourney,
  getRelationship,
  getRelationshipEvaluation,
  getRelationshipTimeline,
  listEmploymentRelationships,
} from '@/lib/api/relationships';
import { getWorkbench } from '@/lib/api/workbench';
import { getOperationFrame } from '@/lib/api/operation';
import { getRequestI18n } from '@/lib/i18n-server';
import { getServerAccessToken } from '@/lib/server-auth';

jest.mock('next/navigation', () => ({
  redirect: (target: string) => {
    throw new Error(`redirect:${target}`);
  },
}));
jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: jest.fn() }));
jest.mock('@/lib/i18n-server', () => ({ getRequestI18n: jest.fn() }));
jest.mock('@/lib/api/workbench', () => ({ getWorkbench: jest.fn() }));
jest.mock('@/lib/api/relationships', () => ({
  getRelationship: jest.fn(),
  getRelationshipTimeline: jest.fn(),
  getRelationshipEvaluation: jest.fn(),
  getContractJourney: jest.fn(),
  listEmploymentRelationships: jest.fn(),
}));
jest.mock('@/lib/api/relationship-workspace', () => ({ getRelationshipWorkspaceViews: jest.fn() }));
jest.mock('@/lib/api/employment-workspace', () => ({ getEmploymentWorkspace: jest.fn() }));
jest.mock('@/lib/api/customer-engagement', () => ({ getCustomerEngagementProgress: jest.fn() }));
jest.mock('@/lib/api/professionals', () => ({ getProfessionalDisclosure: jest.fn() }));
jest.mock('@/lib/api/native-outputs', () => ({ getWorkspaceOutputs: jest.fn() }));
jest.mock('@/components/workbench/WorkbenchShell', () => ({
  WorkbenchShell: (props: { relationshipId: string; handoffToken?: string; copy: { title: string } }) => (
    <output data-testid="workbench">{`${props.relationshipId}|${props.handoffToken ?? 'none'}|${props.copy.title}`}</output>
  ),
}));
jest.mock('@/lib/api/operation', () => ({ getOperationFrame: jest.fn() }));
jest.mock('@/components/customer-workbench/CustomerWorkbench', () => ({
  CustomerWorkbench: (props: { relationshipId: string; today: string }) => (
    <output data-testid="customer-workbench">{`${props.relationshipId}|${props.today.length}`}</output>
  ),
}));
jest.mock('@/components/customer-workbench/HandoffEntry', () => ({
  HandoffEntry: (props: { relationshipId: string; token: string; today: string }) => (
    <output data-testid="handoff-entry">{`${props.relationshipId}|${props.token}|${props.today.length}`}</output>
  ),
}));
jest.mock('@/components/relationships/RelationshipWorkspace', () => ({
  RelationshipWorkspace: () => <output data-testid="legacy-workspace" />,
}));
jest.mock('@/components/relationships/RelationshipPreActivation', () => ({
  RelationshipPreActivation: (props: { availableSkills: unknown[] }) => (
    <output data-testid="pre-activation">{props.availableSkills.length}</output>
  ),
}));
jest.mock('@/components/billing/HireProgress', () => ({
  HireProgress: (props: { state: string; agentName: string; skillsChosen: number; contractAccepted: boolean }) => (
    <output data-testid="hire-progress">
      {`${props.state}|${props.agentName}|${props.skillsChosen}|${props.contractAccepted}`}
    </output>
  ),
}));

const relationshipId = '0f5d4d3a-6f0c-4b6e-9f30-2d4f6a0c1b11';
const params = Promise.resolve({ relationshipId });

function resolved<T>(mock: unknown, value: unknown) {
  jest.mocked(mock as jest.MockedFunction<() => Promise<T>>).mockResolvedValue(value as T);
}

function arrange(state: string, workbench: Awaited<ReturnType<typeof getWorkbench>>, locale = 'en') {
  resolved(getServerAccessToken, 'token');
  resolved(getRequestI18n, { locale });
  resolved(getRelationship, { state, professionalType: 'NEUTRAL' });
  resolved(getRelationshipTimeline, {});
  resolved(getRelationshipEvaluation, {});
  resolved(getContractJourney, {});
  resolved(listEmploymentRelationships, { items: [] });
  resolved(getProfessionalDisclosure, { skills: [{ skillId: 'A' }] });
  resolved(getRelationshipWorkspaceViews, {});
  resolved(getEmploymentWorkspace, {});
  resolved(getCustomerEngagementProgress, {});
  jest.mocked(getWorkbench).mockResolvedValue(workbench);
}

describe('relationship page', () => {
  beforeEach(() => jest.clearAllMocks());

  it('sends a visitor without a session to sign in before reading anything', async () => {
    resolved(getServerAccessToken, undefined);

    await expect(RelationshipPage({ params })).rejects.toThrow('redirect:/login');
    expect(getRelationship).not.toHaveBeenCalled();
  });

  it('opens the workbench for an operating relationship and hands it the link token', async () => {
    arrange('ACTIVE', { state: 'available', snapshot: {} as never });

    render(await RelationshipPage({ params, searchParams: Promise.resolve({ handoff: 'h-token' }) }));

    expect(screen.getByTestId('workbench')).toHaveTextContent(`${relationshipId}|h-token|Workbench`);
    expect(screen.queryByTestId('legacy-workspace')).not.toBeInTheDocument();
    expect(getWorkbench).toHaveBeenCalledWith(relationshipId, 'token');
  });

  it('opens the customer workbench when the agent declares its modes, and keeps the old link on the old workbench', async () => {
    arrange('ACTIVE', { state: 'available', snapshot: {} as never });
    jest.mocked(getOperationFrame).mockResolvedValueOnce({ modes: [] } as never);

    render(await RelationshipPage({ params }));

    expect(screen.getByTestId('customer-workbench')).toHaveTextContent(`${relationshipId}|10`);
    expect(screen.queryByTestId('workbench')).not.toBeInTheDocument();

    render(await RelationshipPage({ params, searchParams: Promise.resolve({ surface: 'overview' }) }));
    expect(screen.getByTestId('workbench')).toBeInTheDocument();
  });

  it('hands a one-time link to the browser to redeem when the agent declares its modes, and never opens the old shell first', async () => {
    arrange('ACTIVE', { state: 'available', snapshot: {} as never });
    jest.mocked(getOperationFrame).mockResolvedValueOnce({ modes: [] } as never);

    render(await RelationshipPage({ params, searchParams: Promise.resolve({ handoff: 'h-test' }) }));

    expect(screen.getByTestId('handoff-entry')).toHaveTextContent(`${relationshipId}|h-test|10`);
    expect(screen.queryByTestId('workbench')).not.toBeInTheDocument();
    expect(screen.queryByTestId('customer-workbench')).not.toBeInTheDocument();
  });

  it('keeps a one-time link on the old workbench when the agent declares no modes', async () => {
    arrange('ACTIVE', { state: 'available', snapshot: {} as never });
    jest.mocked(getOperationFrame).mockResolvedValueOnce(null);

    render(await RelationshipPage({ params, searchParams: Promise.resolve({ handoff: 'h-test' }) }));

    expect(screen.getByTestId('workbench')).toHaveTextContent(`${relationshipId}|h-test|Workbench`);
    expect(screen.queryByTestId('handoff-entry')).not.toBeInTheDocument();
  });

  it('ignores a repeated handoff parameter and uses the customer language', async () => {
    arrange('TRIAL_ACTIVE', { state: 'available', snapshot: {} as never }, 'hi');

    render(await RelationshipPage({ params, searchParams: Promise.resolve({ handoff: ['a', 'b'] }) }));

    expect(screen.getByTestId('workbench')).toHaveTextContent(`${relationshipId}|none|वर्कबेंच`);
  });

  it.each([
    ['disabled', { state: 'disabled' as const }],
    ['unavailable', { state: 'unavailable' as const }],
  ])('falls back to the legacy workspace when the workbench is %s', async (_name, load) => {
    arrange('ACTIVE', load);

    render(await RelationshipPage({ params }));

    expect(screen.getByTestId('legacy-workspace')).toBeInTheDocument();
    expect(screen.queryByTestId('workbench')).not.toBeInTheDocument();
    expect(getRelationshipWorkspaceViews).toHaveBeenCalledWith(relationshipId, 'token');
  });

  it('shows the pre-activation journey with the skills of a configuring relationship and never reads the workbench', async () => {
    arrange('CONFIGURING', { state: 'available', snapshot: {} as never });

    render(await RelationshipPage({ params }));

    expect(screen.getByTestId('pre-activation')).toHaveTextContent('1');
    expect(getWorkbench).not.toHaveBeenCalled();
  });

  it('does not read the skill disclosure for a relationship that is neither configuring nor operating', async () => {
    arrange('PENDING', { state: 'available', snapshot: {} as never });

    render(await RelationshipPage({ params }));

    expect(screen.getByTestId('pre-activation')).toHaveTextContent('0');
    expect(getProfessionalDisclosure).not.toHaveBeenCalled();
    expect(screen.queryByTestId('hire-progress')).not.toBeInTheDocument();
  });

  it.each(['CONFIGURING', 'CONTRACT_PENDING_ACCEPTANCE', 'CONTRACT_ACCEPTED_PENDING_PAYMENT', 'ACTIVATION_PENDING'])(
    'tells a customer in %s what is happening and what is still needed, above the Hire journey, never a blank page',
    async (state) => {
      arrange(state, { state: 'available', snapshot: {} as never });
      resolved(listEmploymentRelationships, {
        items: [{ relationshipId, professionalDisplayName: 'Digital Marketing Professional' }],
      });
      resolved(getRelationshipEvaluation, {
        skills: [{ status: 'ACTIVE' }, { status: 'ENABLED' }, { status: 'PROPOSED' }],
      });
      resolved(getContractJourney, { acceptanceState: 'ACCEPTED' });

      render(await RelationshipPage({ params }));

      expect(screen.getByTestId('hire-progress')).toHaveTextContent(`${state}|Digital Marketing Professional|2|true`);
      expect(screen.getByTestId('pre-activation')).toBeInTheDocument();
    }
  );

  it('names the agent generically while the list does not yet know it, and a pending contract as not accepted', async () => {
    arrange('CONTRACT_PENDING_ACCEPTANCE', { state: 'available', snapshot: {} as never });
    resolved(getContractJourney, null);

    render(await RelationshipPage({ params }));

    expect(screen.getByTestId('hire-progress')).toHaveTextContent('CONTRACT_PENDING_ACCEPTANCE|your agent|0|false');
  });
});

describe('relationship page for a trial on the AI native conversation (WC-221 G-23, G-24)', () => {
  beforeEach(() => jest.clearAllMocks());
  const nativeAnswer = { switchOn: true, outputs: [{ componentKind: 'PUZZLE' }] } as never;
  const trialItem = { relationshipId, professionalDisplayName: 'Pro', acquisitionMode: 'TRIAL' };

  it.each(['TRIAL_ACTIVE', 'STOPPED_EMERGENCY'])('sends a %s trial to the jigsaw workspace', async (state) => {
    arrange(state, { state: 'available', snapshot: {} as never });
    resolved(listEmploymentRelationships, { items: [trialItem] });
    jest.mocked(getWorkspaceOutputs).mockResolvedValue(nativeAnswer);

    await expect(RelationshipPage({ params })).rejects.toThrow(`redirect:/relationships/${relationshipId}/native`);
  });

  it('keeps the older page for a trial whose agent has no AI native conversation, and for a hire', async () => {
    arrange('TRIAL_ACTIVE', { state: 'available', snapshot: {} as never });
    resolved(listEmploymentRelationships, { items: [trialItem] });
    jest.mocked(getWorkspaceOutputs).mockResolvedValue(null);
    render(await RelationshipPage({ params }));
    expect(screen.getByTestId('workbench')).toBeInTheDocument();

    arrange('ACTIVE', { state: 'available', snapshot: {} as never });
    resolved(listEmploymentRelationships, { items: [{ ...trialItem, acquisitionMode: 'HIRE' }] });
    jest.mocked(getWorkspaceOutputs).mockResolvedValue(nativeAnswer);
    render(await RelationshipPage({ params }));
    expect(screen.getAllByTestId('workbench')).toHaveLength(2);
  });
});
