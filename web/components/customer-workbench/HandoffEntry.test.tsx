// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R007
// Constitutional basis: C-001, C-023, C-063
import { render, screen } from '@testing-library/react';
import { frameFixture } from '@/components/operation/operation-test-data';
import { snapshotFixture } from '@/components/workbench/workbench-test-data';
import { handoffCopy } from '@/lib/experience/channels/copy';
import { decisionFromRedemption, HANDOFF_REDEMPTION_ROUTE_AVAILABLE } from '@/lib/experience/channels/handoff';
import { sendWorkbenchCommand } from '@/lib/workbench-client';
import { workbenchMessages } from '@/lib/workbench-i18n';
import { HandoffEntry, planFocus } from './HandoffEntry';

jest.mock('@/lib/workbench-client', () => ({ sendWorkbenchCommand: jest.fn() }));
jest.mock('@/components/workbench/WorkbenchShell', () => ({
  ...jest.requireActual('@/components/workbench/WorkbenchShell'),
  WorkbenchShell: (props: { initialSurface?: string; handoffToken?: string }) => (
    <output data-testid="legacy">{`${props.initialSurface ?? 'none'}|${props.handoffToken ?? 'no-token'}`}</output>
  ),
}));
jest.mock('./CustomerWorkbench', () => ({
  CustomerWorkbench: (props: { focusItemId?: string | null }) => (
    <output data-testid="customer-workbench">{props.focusItemId ?? 'whole-plan'}</output>
  ),
}));

const itemId = '3f2b6c1e-8a4d-4c55-9d0e-1a2b3c4d5e6f';

function redeem(result: { ok: true; data: { purpose: string; contextRef: string | null } } | { ok: false }) {
  const failure = { ok: false, status: 404, problem: { code: 'WORKBENCH_REQUEST_INVALID' }, strongAuthRequired: false };
  const success = result.ok
    ? { ok: true, status: 200, data: { schemaVersion: '1.0', ...result.data }, version: null }
    : failure;
  const mocked = jest.mocked(sendWorkbenchCommand);
  mocked.mockResolvedValue(success as never);
}

function renderEntry() {
  return render(
    <HandoffEntry
      copy={workbenchMessages('en')}
      frame={frameFixture()}
      initial={snapshotFixture()}
      relationshipId="rel-1"
      today="2026-12-03"
      token="h-test"
    />
  );
}

describe('HandoffEntry', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    window.history.replaceState(null, '', '/relationships/rel-1?handoff=h-test');
  });

  it('opens the customer workbench at the plan item the link names, redeems once and clears the address', async () => {
    redeem({ ok: true, data: { purpose: 'WEB_WORKBENCH', contextRef: `plan:${itemId}` } });

    const { rerender } = renderEntry();

    expect(await screen.findByTestId('customer-workbench')).toHaveTextContent(itemId);
    expect(sendWorkbenchCommand).toHaveBeenCalledTimes(1);
    expect(jest.mocked(sendWorkbenchCommand).mock.calls[0].slice(0, 3)).toEqual([
      'rel-1',
      '/handoffs/consume',
      { schemaVersion: '1.0', destinationRef: 'h-test' },
    ]);
    expect(window.location.search).toBe('');
    rerender(
      <HandoffEntry
        copy={workbenchMessages('en')}
        frame={frameFixture()}
        initial={snapshotFixture()}
        relationshipId="rel-1"
        today="2026-12-03"
        token="h-test"
      />
    );
    expect(sendWorkbenchCommand).toHaveBeenCalledTimes(1);
  });

  it('opens the customer workbench on the whole plan when the link names no item', async () => {
    redeem({ ok: true, data: { purpose: 'WEB_WORKBENCH', contextRef: 'plan' } });

    renderEntry();

    expect(await screen.findByTestId('customer-workbench')).toHaveTextContent('whole-plan');
  });

  it.each([null, 'surface:overview'])('opens the legacy workbench for a link naming %s', async (contextRef) => {
    redeem({ ok: true, data: { purpose: 'APPROVAL', contextRef } });

    renderEntry();

    expect(await screen.findByTestId('legacy')).toHaveTextContent('decisions|no-token');
    expect(screen.queryByTestId('customer-workbench')).not.toBeInTheDocument();
  });

  it('says in plain words that an expired, used or foreign link is no use, offers a new one and does not retry', async () => {
    redeem({ ok: false });

    renderEntry();

    expect(await screen.findByRole('alert')).toHaveTextContent('This link has expired or was already used.');
    expect(screen.getByText('Send PLAN on WhatsApp to get a new link.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open my workbench' })).toHaveAttribute('href', '/relationships/rel-1');
    expect(window.location.search).toBe('');
    expect(sendWorkbenchCommand).toHaveBeenCalledTimes(1);
  });
});

describe('HandoffEntry refusal through the handoff surface (WC-232 S14 R05-02..04, P05-A02)', () => {
  beforeEach(() => jest.clearAllMocks());

  it.each([
    [404, 'FOREIGN'],
    [401, 'SIGNED_OUT'],
  ])('shows the %s answer as %s with a way back and no draft-sync claim', async (status, kind) => {
    jest.mocked(sendWorkbenchCommand).mockResolvedValue({
      ok: false,
      status,
      problem: {},
      strongAuthRequired: false,
    } as never);

    const { container } = render(
      <HandoffEntry
        copy={workbenchMessages('en')}
        frame={frameFixture()}
        handoffCopy={handoffCopy('en').copy}
        initial={snapshotFixture()}
        relationshipId="rel-1"
        today="2026-12-03"
        token="h-test"
      />
    );

    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(container.querySelector('[data-decision]')).toHaveAttribute('data-decision', kind);
    expect(screen.getByRole('link', { name: handoffCopy('en').copy.handoffRecover })).toHaveAttribute(
      'href',
      '/relationships/rel-1'
    );
    expect(screen.getByText(handoffCopy('en').copy.draftNotCarried)).toBeInTheDocument();
    expect(sendWorkbenchCommand).toHaveBeenCalledTimes(1);
  });
});

describe('decisionFromRedemption', () => {
  const subject = { relationshipId: 'r', subjectId: 's', subjectVersion: '1' };
  it.each([
    [{ ok: true as const, subject }, 'OPEN'],
    [{ ok: false as const, status: 404 }, 'FOREIGN'],
    [{ ok: false as const, status: 403 }, 'FOREIGN'],
    [{ ok: false as const, status: 401 }, 'SIGNED_OUT'],
  ])('decides %j as %s', (result, kind) => {
    expect(decisionFromRedemption(result)?.kind).toBe(kind);
  });

  it('claims nothing when redemption itself was unavailable', () => {
    expect(decisionFromRedemption({ ok: false, status: 0 })).toBeNull();
    expect(decisionFromRedemption({ ok: false, status: 503 })).toBeNull();
    expect(HANDOFF_REDEMPTION_ROUTE_AVAILABLE).toBe(true);
  });
});

describe('planFocus', () => {
  it.each([
    ['plan', { itemId: null }],
    [`plan:${itemId}`, { itemId }],
    [`plan:${itemId.toUpperCase()}`, { itemId }],
    ['plan:', null],
    ['plan:not-a-guid', null],
    ['surface:overview', null],
    ['planning', null],
    [null, null],
    [undefined, null],
  ])('reads %s', (contextRef, expected) => {
    expect(planFocus(contextRef)).toEqual(expected);
  });
});
