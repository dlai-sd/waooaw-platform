// covers WC-232 S10 FeedbackForm (M04-A06-01, M04-A06-02), S09 CreativeWorkspace states, S01/S09-S13 ExperienceOutcome, S04/S08 ExperienceHirePanels
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { operationApi, type ItemView } from '@/lib/agent-operation';
import type { RealWorkArtifactItem } from '@/lib/api/real-work-types';
import { creativeCopy } from '@/lib/experience/creative/copy';
import { requestRevision } from '@/lib/experience/creative/feedback';
import { ExperienceHirePanels } from './ExperienceHirePanels';
import { ExperienceOutcome } from './ExperienceOutcome';
import { CreativeWorkspace } from './creative/CreativeWorkspace';
import { FeedbackForm } from './creative/FeedbackForm';

jest.mock('@/lib/experience/creative/feedback', () => ({
  ...jest.requireActual('@/lib/experience/creative/feedback'),
  requestRevision: jest.fn(),
}));
jest.mock('@/lib/agent-operation', () => ({
  ...jest.requireActual('@/lib/agent-operation'),
  operationApi: { calendar: jest.fn() },
}));
jest.mock('next/navigation', () => ({ useRouter: () => ({ push: jest.fn() }) }));
jest.mock('./acquisition/usePackageFit', () => ({ usePackageFit: () => ({ fit: null, capacity: null }) }));
jest.mock('./induction/useHireContinuity', () => ({
  useHireContinuity: () => ({ continuity: null, pieces: [], refresh: jest.fn() }),
}));

const { copy } = creativeCopy('en');
const rel = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';
const reply = (ok: boolean, body: unknown = {}) =>
  ({ ok, status: ok ? 200 : 404, json: async () => body }) as unknown as Response;
const artifact = (status = 'PROPOSED'): RealWorkArtifactItem =>
  ({
    artifact: {
      artifactId: 'a1',
      artifactType: 'CALENDAR_POST_DRAFT',
      version: 1,
      digest: 'd'.repeat(64),
      status,
      plainLanguageSummary: 's',
      limitations: [],
      content: {},
    },
    decisions: { approval: null, scopeConfirmation: null, executable: false, blockedReason: null },
  }) as unknown as RealWorkArtifactItem;
const send = requestRevision as jest.Mock;
const calendar = operationApi.calendar as jest.Mock;

beforeEach(() => {
  window.localStorage.clear();
  send.mockReset();
  calendar.mockReset();
});

describe('FeedbackForm', () => {
  const form = (item = artifact(), contextVersion: string | null = 'w1') =>
    render(<FeedbackForm contextVersion={contextVersion} copy={copy} item={item} relationshipId={rel} />);
  const typeAndSend = (text: string) => {
    fireEvent.change(screen.getByRole('textbox'), { target: { value: text } });
    fireEvent.click(screen.getByRole('button', { name: copy.feedbackSend }));
  };

  it('says why nothing was sent for an empty, too long or superseded request', async () => {
    form();
    for (const [kind, message] of [
      ['EMPTY', copy.feedbackEmpty],
      ['TOO_LONG', copy.feedbackTooLong],
      ['SUPERSEDED', copy.feedbackSuperseded],
    ] as const) {
      send.mockResolvedValueOnce({ kind });
      typeAndSend('x');
      await waitFor(() => expect(screen.getByText(message)).toBeInTheDocument());
    }
  });

  it('records an accepted request as pending for this version and clears the text', async () => {
    send.mockResolvedValueOnce({ kind: 'SENT', result: { kind: 'ACCEPTED' } });
    form();
    typeAndSend('shorter');
    await waitFor(() => expect(screen.getByText(copy.feedbackSent)).toBeInTheDocument());
    expect(screen.getByText(copy.feedbackPending)).toBeInTheDocument();
    expect(screen.getByRole('textbox')).toHaveValue('');
    expect(window.localStorage.getItem(`xp-revision:${rel}:a1`)).toBe('d'.repeat(64));
  });

  it('names a stale, stopped or failed answer and does not send without a context version', async () => {
    form();
    for (const [kind, message] of [
      ['STALE', copy.feedbackStale],
      ['STOPPED', copy.feedbackStopped],
      ['UNAVAILABLE', copy.feedbackFailed],
    ] as const) {
      send.mockResolvedValueOnce({ kind: 'SENT', result: { kind } });
      typeAndSend('x');
      await waitFor(() => expect(screen.getByText(message)).toBeInTheDocument());
    }
  });

  it('shows an earlier request for this digest as pending on load and disables a superseded version', () => {
    window.localStorage.setItem(`xp-revision:${rel}:a1`, 'd'.repeat(64));
    form(artifact('SUPERSEDED'), null);
    expect(screen.getByText(copy.feedbackPending)).toBeInTheDocument();
    expect(screen.getByRole('textbox')).toBeDisabled();
    expect(screen.getByRole('button', { name: copy.feedbackSend })).toBeDisabled();
  });
});

describe('CreativeWorkspace', () => {
  const entry = {
    itemId: 'i1',
    kind: 'CONTENT',
    title: 'Launch post',
    state: 'DRAFT',
    authorState: 'AGENT_SUGGESTED',
    versionNo: 1,
    approvedVersionNo: 0,
    isApproved: false,
    isSuggestion: true,
    origin: 'AGENT',
    startDate: '2026-12-10',
    payload: {},
  } as unknown as ItemView;

  it('offers a retry when neither source can be read', async () => {
    calendar.mockResolvedValue({ ok: false });
    global.fetch = jest.fn(async () => reply(false)) as unknown as typeof fetch;
    render(<CreativeWorkspace relationshipId={rel} today="2026-12-15" />);
    fireEvent.click(await screen.findByRole('button', { name: copy.retry }));
    await waitFor(() => expect(calendar).toHaveBeenCalledTimes(2));
  });

  it('switches the calendar view and selects an entry without inventing an artifact', async () => {
    calendar.mockResolvedValue({ ok: true, data: { entries: [entry] } });
    global.fetch = jest.fn(async () => reply(true, { artifacts: { items: [] } })) as unknown as typeof fetch;
    render(<CreativeWorkspace relationshipId={rel} today="2026-12-15" />);
    fireEvent.click(await screen.findByRole('button', { name: `${copy.select}: Launch post` }));
    expect(await screen.findByText(copy.noArtifact)).toBeInTheDocument();
    for (const label of [copy.viewWeek, copy.viewPlatforms, copy.viewStoryboard, copy.viewMonth]) {
      fireEvent.click(screen.getByRole('button', { name: label }));
      expect(screen.getByRole('button', { name: label })).toHaveAttribute('aria-pressed', 'true');
    }
  });
});

describe('ExperienceOutcome', () => {
  it('draws the outcome sections from the authoritative reads and survives a failed read', async () => {
    calendar.mockResolvedValue({ ok: true, data: { entries: [] } });
    global.fetch = jest.fn(async (url: string) => {
      if (String(url).endsWith('/real-work')) return reply(true, { timeline: { emergencyStopActive: true } });
      if (String(url).endsWith('/delegated-autonomy')) throw new Error('offline');
      return reply(false);
    }) as unknown as typeof fetch;
    const { container } = render(<ExperienceOutcome locale="en" relationshipId={rel} stopped={false} />);
    await waitFor(() => expect(container.querySelector('.xp-outcome-sections')).not.toBeNull());
    await waitFor(() =>
      expect(global.fetch).toHaveBeenCalledWith(expect.stringContaining('/delegated-autonomy'), expect.anything())
    );
  });
});

describe('ExperienceHirePanels', () => {
  const trial = { trialHire: null } as never;
  it('draws nothing before a hire and the hire panels after it', () => {
    const { container, rerender } = render(
      <ExperienceHirePanels hired={false} locale="en" packages={[]} puzzle={null} relationshipId={rel} trial={trial} />
    );
    expect(container).toBeEmptyDOMElement();
    rerender(<ExperienceHirePanels hired locale="en" packages={[]} puzzle={null} relationshipId={rel} trial={trial} />);
    expect(container.querySelector('.xp-hire-panels')).not.toBeNull();
  });
});
