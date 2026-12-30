// covers S01 M01-09 (approving does not publish); S09 P03-A02-02, M04-A13-02, M04-A13-03, M04-A13-04, BP04-02, BP04-03, BP04-04, BP04-05, BP04-10-b, ADD-14; S10 ADD-11, ADD-12, ADD-36, M04-A08-01, M04-A09-01, M04-A09-02, M04-A09-03, M04-A09-04, R06-03, M04-A14-01, M04-A14-02, P03-A01-02, P03-A01-03, R06-01, J06-04
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import type { ItemView } from '@/lib/agent-operation';
import type { RealWorkArtifactItem } from '@/lib/api/real-work-types';
import { creativeCopy } from '@/lib/experience/creative/copy';
import { postFacts } from '@/lib/experience/creative/model';
import { ArtifactView } from './ArtifactView';
import { CampaignBrief } from './CreativeWorkspace';
import { DecisionPanel } from './DecisionPanel';

const { copy } = creativeCopy('en');
const context = { workspaceVersion: 'w1', manifestVersion: 'm1', decisionSpaceVersion: 1 };
const digest = 'a'.repeat(64);
const approval = { kind: 'APPROVAL' as const, evidenceId: 'e', decidedAt: '2026-01-01T00:00:00Z' };
const make = (
  decisions: Partial<RealWorkArtifactItem['decisions']> = {},
  content: unknown = {}
): RealWorkArtifactItem => ({
  artifact: {
    artifactId: '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11',
    artifactType: 'CALENDAR_POST_DRAFT',
    version: 2,
    digest,
    status: 'PROPOSED',
    plainLanguageSummary: 'A post',
    limitations: ['No executor'],
    content,
  },
  decisions: { approval: null, scopeConfirmation: null, executable: false, blockedReason: null, ...decisions },
});

function panel(item: RealWorkArtifactItem, claim = { kind: 'PLAN_ONLY' } as const) {
  return render(
    <DecisionPanel
      claim={claim}
      commandContext={context}
      copy={copy}
      facts={postFacts({})}
      item={item}
      onDecided={jest.fn()}
      relationshipId="0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11"
    />
  );
}

describe('ArtifactView', () => {
  it('shows version, limitations, checks and an unavailable preview, never an image', () => {
    const item = make(
      {},
      {
        media: [{ assetRef: 'asset-1', aiGenerated: true }],
        format: 'reel',
        reviewChecks: [{ checkId: 'tone', passed: true, detail: '' }],
      }
    );
    const { container } = render(<ArtifactView caption="Hello" chain={[item]} copy={copy} item={item} />);
    expect(screen.getByText(/Version 2/)).toBeInTheDocument();
    expect(screen.getByText('No executor')).toBeInTheDocument();
    expect(screen.getByText(/Preview unavailable/)).toBeInTheDocument();
    expect(screen.getByText(/No video or audio exists/)).toBeInTheDocument();
    expect(container.querySelector('img, video, audio')).toBeNull();
  });
});

describe('DecisionPanel', () => {
  it('offers only approval first and says approving does not publish', () => {
    panel(make());
    expect(screen.getByRole('button', { name: copy.approveAction })).toBeEnabled();
    expect(screen.getByRole('button', { name: copy.scopeAction })).toBeDisabled();
    expect(screen.getByText(/does not publish/)).toBeInTheDocument();
  });

  it('refuses a fresh scope act when the approval has expired and says so', () => {
    panel(make({ approval, blockedReason: 'APPROVAL_EXPIRED' }));
    expect(screen.getByText(copy.approvalExpired)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: copy.scopeAction })).toBeDisabled();
  });

  it('shows plan only as plan only and no receipt', () => {
    panel(make());
    expect(screen.getByText(copy.claimPlanOnly)).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: copy.receiptTitle })).toBeNull();
  });

  it('shows a queued item as waiting, not done', () => {
    panel(make({ approval, scopeConfirmation: approval, executable: true }), {
      kind: 'PENDING',
      state: 'QUEUED',
    } as never);
    expect(screen.getByText(/Waiting, not done: Queued/)).toBeInTheDocument();
  });

  it('sends the approval as the one explicit act', async () => {
    const fetchMock = jest.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({ state: 'ACCEPTED' }) });
    global.fetch = fetchMock as unknown as typeof fetch;
    panel(make());
    fireEvent.click(screen.getByRole('button', { name: copy.approveAction }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toMatchObject({
      kind: 'ACCEPT_ARTIFACT_VERSION',
      artifactDigest: digest,
    });
  });
});

describe('review surfaces', () => {
  it('shows the actual caption, the AI-made flag and where the facts came from (BP04-10-b, M04-A13-04)', () => {
    const item = make(
      {},
      { media: [{ assetRef: 'asset-1', aiGenerated: true }], evidence: [{ id: 'ev-7', provenance: 'OBSERVED' }] }
    );
    render(<ArtifactView caption="Fresh bread at 7am" chain={[item]} copy={copy} item={item} />);
    expect(screen.getByText('Fresh bread at 7am')).toBeInTheDocument();
    expect(screen.getByText(new RegExp(copy.aiMade))).toBeInTheDocument();
    expect(screen.getByText(copy.provenance)).toBeInTheDocument();
    expect(screen.getByText('ev-7').tagName).toBe('BDI');
    expect(screen.getByText('ev-7').closest('li')).toHaveTextContent('ev-7 · observed');
  });

  it('shows the recorded scope: this item, this version, the channel, the account and the timing (M04-A09-01..04)', () => {
    const scope = { platform: 'FACEBOOK', accountId: 'page-1', windowStart: '2026-12-10', windowEnd: '2026-12-11' };
    panel(make({ approval, scopeConfirmation: { ...approval, kind: 'SCOPE_CONFIRMATION', scope } as never }));
    expect(screen.getByText(new RegExp(`${copy.scopeItem}; ${copy.scopeDigest}`))).toBeInTheDocument();
    expect(
      screen.getByText(new RegExp(`${copy.scopeChannel}: FACEBOOK · ${copy.scopeAccount}: page-1`))
    ).toBeInTheDocument();
    expect(screen.getByText(new RegExp(`${copy.scopeTiming}: 2026-12-10 – 2026-12-11`))).toBeInTheDocument();
    expect(screen.getByText(digest.slice(0, 12), { selector: 'code' })).toBeInTheDocument();
  });

  it('says plainly that an execution failed (M04-A14-02)', () => {
    panel(make({ approval, scopeConfirmation: approval, executable: true }), { kind: 'FAILED', reason: 'E' } as never);
    expect(screen.getByText(copy.claimFailed)).toBeInTheDocument();
  });

  it('draws the brief direction: theme, palette, narrative, tone and objective, and not set where the brief has none (BP04-02..05)', () => {
    const brief = {
      itemId: 'b1',
      kind: 'CAMPAIGN_BRIEF',
      title: 'Spring',
      state: 'APPROVED',
      payload: { theme: 'Spring', palette: ['#fff', '#000'], narrative: 'Fresh start', tone: 'Warm' },
    } as unknown as ItemView;
    render(<CampaignBrief brief={brief} copy={copy} />);
    const row = (label: string) => screen.getByText(label).closest('div') as HTMLElement;
    expect(row(copy.palette)).toHaveTextContent('#fff, #000');
    expect(row(copy.narrative)).toHaveTextContent('Fresh start');
    expect(row(copy.tone)).toHaveTextContent('Warm');
    expect(row(copy.objective)).toHaveTextContent(copy.notSet);
  });
});
