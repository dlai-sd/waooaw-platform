import { render, screen, within } from '@testing-library/react';
import MyProfessionalsPage from '@/app/(application)/professionals/mine/page';
import { getServerAccessToken } from '@/lib/server-auth';
import { getIdentitySession } from '@/lib/api/identity';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import { resolvePlatformAccess } from '@/lib/platform-access-server';

const originalFetch = global.fetch;

jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: jest.fn() }));
jest.mock('@/lib/api/identity', () => ({ getIdentitySession: jest.fn() }));
jest.mock('@/lib/api/relationships', () => ({ listEmploymentRelationships: jest.fn() }));
jest.mock('@/lib/platform-access-server', () => ({
  resolvePlatformAccess: jest.fn().mockResolvedValue({ administrator: false, founder: false }),
}));
jest.mock('@/lib/i18n-server', () => ({
  getRequestI18n: async () => ({
    messages: {
      myExperts: 'My Agents',
      noProfessionalRelationships: 'No employed professionals yet.',
      returnHome: 'Return home',
    },
  }),
}));

const mockGetServerAccessToken = jest.mocked(getServerAccessToken);
const mockGetIdentitySession = jest.mocked(getIdentitySession);
const mockListEmploymentRelationships = jest.mocked(listEmploymentRelationships);

describe('MyProfessionalsPage', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    global.fetch = jest.fn().mockResolvedValue({ ok: true, status: 204 });
    mockGetServerAccessToken.mockResolvedValue('server-token');
    mockGetIdentitySession.mockResolvedValue({ kind: 'ready', session: {} as never });
  });

  afterAll(() => {
    global.fetch = originalFetch;
  });

  it('renders each authoritative relationship as a separate expert workspace', async () => {
    mockListEmploymentRelationships.mockResolvedValue({
      schemaVersion: '1.0.0',
      producedAt: new Date('2026-08-10T12:00:00Z'),
      items: [
        {
          relationshipId: 'relationship-1',
          agentInstanceId: 'agent-1',
          professionalDisplayName: 'Local growth expert',
          professionalType: 'DMA',
          acquisitionMode: 'TRIAL',
          lifecycleState: 'TRIAL_ACTIVE',
          trialStatus: 'EXPIRED',
          currentGoalSummary: 'Grow leads',
          unreadState: 'NONE',
          availabilityState: 'AVAILABLE',
          currencyState: 'CURRENT',
          configurationState: 'IN_PROGRESS',
          enabledSkillCount: 2,
          pendingSkillCount: 1,
          currentWorkSummary: 'Drafting local campaign plan',
          performanceSummary: 'No evidenced performance summary is available yet.',
          billingSummary: 'No current billing amount is available in this summary.',
          nextActionLabel: 'Open conversation',
          lastAuthoritativelyConfirmedAt: new Date('2026-08-10T10:00:00Z'),
          resumeTarget: { surface: 'CONVERSATION', relationshipId: 'resume-relationship-1' },
        },
        {
          relationshipId: 'relationship-2',
          agentInstanceId: 'agent-2',
          professionalDisplayName: 'Retention expert',
          professionalType: 'DMA',
          acquisitionMode: 'HIRE',
          lifecycleState: 'ACTIVE',
          currentGoalSummary: 'Improve renewals',
          unreadState: 'ACTION_REQUIRED',
          availabilityState: 'AVAILABLE',
          currencyState: 'CURRENT',
          configurationState: 'COMPLETE',
          enabledSkillCount: 3,
          pendingSkillCount: 0,
          blockerSummary: 'Contract review is required.',
          performanceSummary: 'Renewals improved by 4%',
          billingSummary: 'Next charge ₹2,499',
          nextActionLabel: 'Review contract',
          lastAuthoritativelyConfirmedAt: new Date('2026-08-10T11:00:00Z'),
          resumeTarget: { surface: 'CONVERSATION', relationshipId: 'relationship-2' },
        },
      ],
    });

    render(await MyProfessionalsPage());

    expect(screen.getByRole('heading', { name: 'My Agents' })).toBeVisible();
    const experts = screen.getAllByRole('listitem');
    expect(experts).toHaveLength(2);
    expect(within(experts[0]).getByText('TRIAL MODE')).toBeVisible();
    expect(within(experts[0]).getByText('EXPIRED')).toBeVisible();
    expect(within(experts[0]).getByText('2 enabled · 1 pending')).toBeVisible();
    expect(within(experts[0]).getByRole('link', { name: /Open conversation/ })).toHaveAttribute(
      'href',
      '/relationships/resume-relationship-1'
    );
    expect(within(experts[1]).getByText('Contract review is required.')).toBeVisible();
    expect(within(experts[1]).getByText('HIRE MODE')).toBeVisible();
    expect(within(experts[1]).getByRole('link', { name: /Review contract/ })).toHaveAttribute(
      'href',
      '/relationships/relationship-2'
    );
    expect(mockListEmploymentRelationships).toHaveBeenCalledWith('server-token');
  });

  it('tells a brand-new Trial customer what to do next instead of showing empty counts', async () => {
    mockListEmploymentRelationships.mockResolvedValue({
      schemaVersion: '1.0.0',
      producedAt: new Date('2026-08-10T12:00:00Z'),
      items: [
        {
          relationshipId: 'relationship-new',
          agentInstanceId: 'agent-new',
          professionalDisplayName: 'Digital Marketing Professional',
          professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
          acquisitionMode: 'TRIAL',
          lifecycleState: 'TRIAL_ACTIVE',
          unreadState: 'NONE',
          availabilityState: 'AVAILABLE',
          currencyState: 'CURRENT',
          configurationState: 'IN_PROGRESS',
          enabledSkillCount: 0,
          pendingSkillCount: 0,
          performanceSummary: 'No evidenced performance summary is available yet.',
          billingSummary: 'No current billing amount is available in this summary.',
          nextActionLabel: 'Open conversation',
          lastAuthoritativelyConfirmedAt: new Date('2026-08-10T10:00:00Z'),
          resumeTarget: { surface: 'CONVERSATION', relationshipId: 'relationship-new' },
        },
      ],
    });

    render(await MyProfessionalsPage());

    expect(screen.getByRole('heading', { name: 'Digital Marketing Professional' })).toBeVisible();
    expect(screen.queryByText('0 enabled · 0 pending')).not.toBeInTheDocument();
    expect(screen.getByText('Skills are added as you set up your first goal.')).toBeVisible();
    expect(screen.getByText(/Open the conversation and tell your agent what you want/)).toBeVisible();
  });

  it('shows plain wording instead of the internal professional code, and a next step under Setup', async () => {
    mockListEmploymentRelationships.mockResolvedValue({
      schemaVersion: '1.0.0',
      producedAt: new Date('2026-08-10T12:00:00Z'),
      items: [
        {
          relationshipId: 'relationship-new',
          agentInstanceId: 'agent-new',
          professionalDisplayName: 'Digital Marketing Professional',
          professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
          professionalVersion: '1.0.0',
          acquisitionMode: 'TRIAL',
          lifecycleState: 'TRIAL_ACTIVE',
          unreadState: 'NONE',
          availabilityState: 'AVAILABLE',
          currencyState: 'CURRENT',
          configurationState: 'IN_PROGRESS',
          enabledSkillCount: 0,
          pendingSkillCount: 0,
          performanceSummary: 'No evidenced performance summary is available yet.',
          billingSummary: 'No current billing amount is available in this summary.',
          nextActionLabel: 'Open conversation',
          lastAuthoritativelyConfirmedAt: new Date('2026-08-10T10:00:00Z'),
          resumeTarget: { surface: 'CONVERSATION', relationshipId: 'relationship-new' },
        },
      ],
    });

    render(await MyProfessionalsPage());

    expect(screen.getByText('Version 1.0.0')).toBeVisible();
    expect(screen.queryByText(/DIGITAL_MARKETING_LOCAL_SERVICE/)).not.toBeInTheDocument();
    expect(screen.getByText(/IN PROGRESS/)).toHaveTextContent(
      'IN PROGRESSOpen the conversation and tell your agent your first goal.'
    );
  });

  it('shows no version line when the version is not supplied, and no next step once setup is complete', async () => {
    mockListEmploymentRelationships.mockResolvedValue({
      schemaVersion: '1.0.0',
      producedAt: new Date('2026-08-10T12:00:00Z'),
      items: [
        {
          relationshipId: 'relationship-done',
          agentInstanceId: 'agent-done',
          professionalDisplayName: 'Retention expert',
          professionalType: 'DMA',
          acquisitionMode: 'HIRE',
          lifecycleState: 'ACTIVE',
          unreadState: 'NONE',
          availabilityState: 'AVAILABLE',
          currencyState: 'CURRENT',
          configurationState: 'COMPLETE',
          enabledSkillCount: 3,
          pendingSkillCount: 0,
          performanceSummary: 'Renewals improved by 4%',
          billingSummary: 'Next charge ₹2,499',
          nextActionLabel: 'Open conversation',
          lastAuthoritativelyConfirmedAt: new Date('2026-08-10T11:00:00Z'),
          resumeTarget: { surface: 'CONVERSATION', relationshipId: 'relationship-done' },
        },
      ],
    });

    render(await MyProfessionalsPage());

    expect(screen.queryByText(/Version/)).not.toBeInTheDocument();
    expect(screen.queryByText('DMA')).not.toBeInTheDocument();
    expect(screen.getByText('COMPLETE')).toHaveTextContent(/^COMPLETE$/);
  });

  it('says Paused until and Ending on from billing, and Active when billing reports neither', async () => {
    const hire = (relationshipId: string, name: string, extra: Record<string, unknown> = {}) => ({
      relationshipId,
      agentInstanceId: `agent-${relationshipId}`,
      professionalDisplayName: name,
      professionalType: 'DMA',
      acquisitionMode: 'HIRE' as const,
      lifecycleState: 'ACTIVE' as const,
      unreadState: 'NONE' as const,
      availabilityState: 'AVAILABLE' as const,
      currencyState: 'CURRENT' as const,
      configurationState: 'COMPLETE' as const,
      enabledSkillCount: 1,
      pendingSkillCount: 0,
      performanceSummary: 'No evidenced performance summary is available yet.',
      billingSummary: 'No current billing amount is available in this summary.',
      nextActionLabel: 'View work',
      lastAuthoritativelyConfirmedAt: new Date('2026-08-10T11:00:00Z'),
      resumeTarget: { surface: 'WORK' as const, relationshipId },
      ...extra,
    });
    mockListEmploymentRelationships.mockResolvedValue({
      schemaVersion: '1.0.0',
      producedAt: new Date('2026-08-10T12:00:00Z'),
      items: [
        hire('paused', 'Paused expert', {
          commercialState: 'PAUSED',
          commercialStateUntil: new Date('2027-01-20T00:00:00Z'),
          availabilityState: 'PAUSED',
        }),
        hire('ending', 'Ending expert', {
          commercialState: 'ENDING',
          commercialStateUntil: new Date('2027-01-31T00:00:00Z'),
        }),
        hire('running', 'Running expert'),
      ],
    });

    render(await MyProfessionalsPage());

    const [paused, ending, running] = screen.getAllByRole('listitem');
    expect(within(paused).getByText('Paused until 20 January 2027')).toBeVisible();
    expect(within(paused).queryByText('ACTIVE')).not.toBeInTheDocument();
    expect(within(ending).getByText('Ending on 31 January 2027')).toBeVisible();
    expect(within(ending).queryByText('ACTIVE')).not.toBeInTheDocument();
    expect(within(running).getByText('ACTIVE')).toBeVisible();
  });

  it('shows an honest marketplace path when no relationship exists', async () => {
    mockListEmploymentRelationships.mockResolvedValue({
      schemaVersion: '1.0.0',
      producedAt: new Date('2026-08-10T12:00:00Z'),
      items: [],
    });

    render(await MyProfessionalsPage());

    expect(screen.getByRole('heading', { name: 'Hire or try a WAOOAW AI Agent now.' })).toBeVisible();
    expect(screen.getByRole('link', { name: /Browse Marketplace/ })).toHaveAttribute('href', '/marketplace');
    expect(screen.queryByRole('complementary')).not.toBeInTheDocument();
  });

  it('shows the full My Agents empty workspace before registration', async () => {
    mockGetIdentitySession.mockResolvedValue({ kind: 'registration-required' });

    render(await MyProfessionalsPage());

    expect(screen.getByRole('heading', { name: 'Hire or try a WAOOAW AI Agent now.' })).toBeVisible();
    expect(mockListEmploymentRelationships).not.toHaveBeenCalled();
  });

  it('tells a Founder or staff account that customer pages are for customers instead of inviting registration (WC-221 F-12)', async () => {
    mockGetIdentitySession.mockResolvedValue({ kind: 'registration-required' });
    jest.mocked(resolvePlatformAccess).mockResolvedValueOnce({ administrator: true, founder: true } as never);

    render(await MyProfessionalsPage());

    expect(
      screen.getByRole('heading', { name: 'This is a Founder account. Customer pages are for customers.' })
    ).toBeVisible();
    expect(screen.getByRole('link', { name: /Open Founder home/ })).toHaveAttribute('href', '/founder');
    expect(screen.queryByText(/begin registration/)).not.toBeInTheDocument();
  });

  it('requires sign-in before reading employed professionals', async () => {
    mockGetServerAccessToken.mockResolvedValue(undefined);

    render(await MyProfessionalsPage());

    expect(screen.getByText('Sign in again to view your employed professionals.')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login');
    expect(mockListEmploymentRelationships).not.toHaveBeenCalled();
  });

  it('does not invent experts when the authoritative relationship list fails', async () => {
    mockListEmploymentRelationships.mockRejectedValue(new Error('upstream unavailable'));

    render(await MyProfessionalsPage());

    expect(screen.getByText('Your authoritative relationship list could not be retrieved.')).toBeVisible();
    expect(screen.queryByRole('listitem')).not.toBeInTheDocument();
  });
});
