// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012, WC186-R013, WC186-R015
// Constitutional basis: C-007, C-023, C-049, C-059, C-063, C-088

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { fakeResponse } from '@/lib/pricing-admin-test-data';
import type { FounderAlert, MoneyOverview, RefundRequest } from '@/lib/api/founder';
import { savePendingStepUp } from '@/lib/step-up-resume';
import { DiscrepancyList } from './DiscrepancyList';
import { FounderAlerts } from './FounderAlerts';
import { GoLiveChecklist } from './GoLiveChecklist';
import { RefundTable } from './MoneyTables';
import { RealMoneySwitch } from './RealMoneySwitch';

const refresh = jest.fn();
jest.mock('next/navigation', () => ({ useRouter: () => ({ refresh }) }));
jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));

const originalFetch = global.fetch;

afterEach(() => {
  global.fetch = originalFetch;
  refresh.mockClear();
  sessionStorage.clear();
});

const gate = (overrides: Partial<MoneyOverview['gate']> = {}): MoneyOverview['gate'] => ({
  environment: 'demo',
  paymentMode: 'TEST',
  realMoneyEnabled: false,
  changedBy: null,
  changedAt: null,
  reason: null,
  canTurnOn: false,
  turnOnBlockedReason: 'Real money can be turned on only in Production, in LIVE mode.',
  history: [],
  ...overrides,
});

const production = gate({ environment: 'production', paymentMode: 'LIVE', canTurnOn: true, turnOnBlockedReason: null });

const lastBody = () => JSON.parse(String(jest.mocked(global.fetch).mock.calls.at(-1)?.[1]?.body));

test('on Demo the switch is shown disabled with the reason and can never be pressed', () => {
  global.fetch = jest.fn();
  render(<RealMoneySwitch gate={gate()} />);

  const turnOn = screen.getByRole('button', { name: 'Turn real money on' });
  expect(turnOn).toBeDisabled();
  expect(turnOn).toHaveAccessibleDescription(/only in Production, in LIVE mode/);
  expect(screen.getByText(/Real money is/)).toHaveTextContent('OFF in demo (TEST mode)');
  fireEvent.click(turnOn);
  expect(global.fetch).not.toHaveBeenCalled();
});

test('in Production turning on needs a written reason and asks for the sign-in when the platform wants one', async () => {
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(403, { code: 'FOUNDER_STEP_UP_REQUIRED' }));
  render(<RealMoneySwitch gate={production} />);

  fireEvent.click(screen.getByRole('button', { name: 'Turn real money on' }));
  expect(screen.getByRole('alert')).toHaveTextContent('Write your reason first');
  expect(global.fetch).not.toHaveBeenCalled();

  fireEvent.change(screen.getByLabelText('Your reason, in writing'), { target: { value: 'Decision of 1 December' } });
  fireEvent.click(screen.getByRole('button', { name: 'Turn real money on' }));

  expect(await screen.findByRole('button', { name: 'Confirm with multi-factor sign-in' })).toBeInTheDocument();
  expect(screen.getByRole('alert')).toHaveTextContent('Confirm your identity again with a fresh sign-in');
  expect(lastBody()).toEqual({ schemaVersion: '1.0', enabled: true, reason: 'Decision of 1 December' });
  expect(refresh).not.toHaveBeenCalled();
});

test('a refusal outside Production is shown in words even if the control was reached', async () => {
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(409, { code: 'MONEY_GATE_NOT_PRODUCTION' }));
  render(<RealMoneySwitch gate={production} />);

  fireEvent.change(screen.getByLabelText('Your reason, in writing'), { target: { value: 'Try' } });
  fireEvent.click(screen.getByRole('button', { name: 'Turn real money on' }));

  expect(await screen.findByRole('alert')).toHaveTextContent('only in Production, in LIVE mode');
  expect(screen.queryByRole('button', { name: 'Confirm with multi-factor sign-in' })).toBeNull();
});

test('turning on with a fresh sign-in succeeds and the page refreshes', async () => {
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(200, {}));
  render(<RealMoneySwitch gate={production} />);

  fireEvent.change(screen.getByLabelText('Your reason, in writing'), { target: { value: 'Written decision' } });
  fireEvent.click(screen.getByRole('button', { name: 'Turn real money on' }));

  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Real money is now ON.'));
  expect(refresh).toHaveBeenCalled();
});

test('turning off is one press with no sign-in and a default reason, and shows who changed it and when', async () => {
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(200, {}));
  const on = gate({
    environment: 'production',
    paymentMode: 'LIVE',
    realMoneyEnabled: true,
    canTurnOn: true,
    turnOnBlockedReason: null,
    changedBy: 'founder-subject-1',
    changedAt: '2026-12-01T09:30:00Z',
    reason: 'Written decision',
    history: [
      {
        realMoneyEnabled: true,
        environment: 'production',
        changedBy: 'founder-subject-1',
        stepUp: true,
        reason: 'Written decision',
        changedAt: '2026-12-01T09:30:00Z',
      },
    ],
  });
  render(<RealMoneySwitch gate={on} />);

  expect(
    screen.getByText(/Last changed by founder-subject-1 on 2026-12-01 09:30 UTC: Written decision/)
  ).toBeInTheDocument();
  expect(screen.getByText(/turned ON by founder-subject-1 \(fresh sign-in\)/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Turn real money on' })).toBeDisabled();
  fireEvent.click(screen.getByRole('button', { name: 'Turn real money off now' }));

  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Real money is now OFF.'));
  expect(lastBody()).toEqual({ schemaVersion: '1.0', enabled: false, reason: 'Turned off by the Founder' });
});

test('after the fresh sign-in the reason comes back and turning on is pressed again on purpose', async () => {
  savePendingStepUp('founder.money-gate', { reason: 'Decision of 1 December' });
  global.fetch = jest.fn();
  render(<RealMoneySwitch gate={production} />);

  await waitFor(() => expect(screen.getByLabelText('Your reason, in writing')).toHaveValue('Decision of 1 December'));
  expect(
    screen.getByText(/You are signed in with extra security. Press Turn real money on to continue./)
  ).toBeInTheDocument();
  expect(global.fetch).not.toHaveBeenCalled();
});

const discrepancy = {
  discrepancyId: '44444444-4444-4444-8444-444444444444',
  kind: 'PAYMENT_WITHOUT_INVOICE',
  reference: 'pay_123',
  expectedPaise: 59900,
  observedPaise: 0,
  detectedAt: '2026-11-30T03:00:00Z',
  resolvedAt: null,
  resolvedBy: null,
};
const evidence = '55555555-5555-4555-8555-555555555555';

test('an open discrepancy says new charges are blocked, in words, with the way to resolve it', () => {
  render(<DiscrepancyList chargesBlocked discrepancies={[discrepancy]} />);

  expect(screen.getByRole('alert')).toHaveTextContent('New charges are blocked.');
  expect(screen.getByRole('alert')).toHaveTextContent('1 discrepancy');
  expect(screen.getByText('A payment was taken but no tax invoice exists for it')).toBeInTheDocument();
  expect(screen.getByText(/Reference pay_123. Expected INR 599.00, found INR 0.00/)).toBeInTheDocument();
  expect(screen.getByText(/To resolve one: find the payment/)).toBeInTheDocument();
});

test('with nothing open the page says charges are not held up', () => {
  render(
    <DiscrepancyList chargesBlocked={false} discrepancies={[{ ...discrepancy, resolvedAt: '2026-11-30T04:00:00Z' }]} />
  );

  expect(screen.getByText(/No open discrepancy/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Resolve with evidence' })).toBeNull();
});

test('resolving needs an evidence id, asks for the sign-in when needed, and refreshes when done', async () => {
  global.fetch = jest
    .fn()
    .mockResolvedValueOnce(fakeResponse(403, { code: 'FOUNDER_STEP_UP_REQUIRED' }))
    .mockResolvedValueOnce(fakeResponse(200, { resolved: true }));
  render(<DiscrepancyList chargesBlocked discrepancies={[discrepancy]} />);

  fireEvent.click(screen.getByRole('button', { name: 'Resolve with evidence' }));
  expect(screen.getByText(/Paste the evidence id \(a UUID\)/)).toBeInTheDocument();
  expect(global.fetch).not.toHaveBeenCalled();

  fireEvent.change(screen.getByLabelText('Evidence id'), { target: { value: evidence } });
  fireEvent.click(screen.getByRole('button', { name: 'Resolve with evidence' }));
  expect(await screen.findByRole('button', { name: 'Confirm with multi-factor sign-in' })).toBeInTheDocument();
  expect(String(jest.mocked(global.fetch).mock.calls[0][0])).toBe(
    `/api/admin/founder/money/discrepancies/${discrepancy.discrepancyId}/resolve`
  );

  fireEvent.click(screen.getByRole('button', { name: 'Resolve with evidence' }));
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Resolved.'));
  expect(refresh).toHaveBeenCalled();
  expect(lastBody()).toEqual({ schemaVersion: '1.0', evidenceId: evidence });
});

test("the go-live checklist shows each fact done or missing and each decision as the Founder's", () => {
  render(
    <GoLiveChecklist
      cleanDays={7}
      demoRuns={3}
      items={[
        { id: 'GST_IDENTITY', label: 'GST identity confirmed', state: 'FOUNDER_TO_CONFIRM', detail: 'Configured.' },
        { id: 'RAZORPAY_LIVE', label: 'Razorpay live account', state: 'NOT_MET', detail: 'In TEST mode.' },
        { id: 'DEMO_HIRE_RUNS', label: '3 Demo Hire runs completed', state: 'MET', detail: '3 hires completed.' },
      ]}
    />
  );

  const items = within(screen.getByRole('region', { name: 'Go-live checklist' })).getAllByRole('listitem');
  expect(items[0]).toHaveTextContent('Yours to confirm: GST identity confirmed');
  expect(items[1]).toHaveTextContent('Missing: Razorpay live account');
  expect(items[2]).toHaveTextContent('Done: 3 Demo Hire runs completed');
  expect(screen.getByText(/7 clean days, 3 Demo Hire runs/)).toBeInTheDocument();
});

const alert = (overrides: Partial<FounderAlert> = {}): FounderAlert => ({
  code: 'FOUNDER_PAYMENT_FAILED_0123456789ABCDEF',
  kind: 'PAYMENT_FAILED',
  eventKey: 'PAYMENT_FAILED:evt_1',
  summary: 'A payment failed (pay_9).',
  actionPath: '/admin/sales',
  occurredAt: '2026-11-30T08:00:00Z',
  raisedAt: '2026-11-30T08:01:00Z',
  newlyRaised: true,
  acknowledged: false,
  ...overrides,
});

test('each alert says what happened once and links to where the Founder acts', () => {
  render(
    <FounderAlerts
      alerts={[
        alert(),
        alert({
          code: 'D',
          kind: 'DISCREPANCY_OPEN',
          actionPath: '/admin/money',
          newlyRaised: false,
          summary: 'Books differ.',
        }),
        alert({
          code: 'G',
          kind: 'RENEWAL_IN_GRACE',
          actionPath: '/admin/sales/22222222-2222-4222-8222-222222222222',
          summary: 'Grace.',
        }),
        alert({ code: 'X', acknowledged: true, summary: 'Handled one.' }),
        alert({ code: 'Z', kind: 'REFUND_REQUESTED', actionPath: 'https://evil.example/x', summary: 'Refund.' }),
      ]}
    />
  );

  const items = screen.getAllByRole('listitem');
  expect(items).toHaveLength(4);
  expect(within(items[0]).getByRole('link', { name: 'Open' })).toHaveAttribute('href', '/admin/sales');
  expect(items[0]).toHaveTextContent('New');
  expect(within(items[1]).getByRole('link', { name: 'Open' })).toHaveAttribute('href', '/admin/money');
  expect(items[1]).not.toHaveTextContent('New');
  expect(within(items[2]).getByRole('link', { name: 'Open' })).toHaveAttribute(
    'href',
    '/admin/sales/22222222-2222-4222-8222-222222222222'
  );
  expect(within(items[3]).getByRole('link', { name: 'Open' })).toHaveAttribute('href', '/admin/money');
  expect(screen.queryByText('Handled one.')).toBeNull();
});

test('with no alert the page says nothing needs the Founder, and an unreadable feed is said plainly', () => {
  const { rerender } = render(<FounderAlerts alerts={[]} />);
  expect(screen.getByText(/Nothing needs you/)).toBeInTheDocument();

  rerender(<FounderAlerts alerts={null} />);
  expect(screen.getByRole('status')).toHaveTextContent('could not be read just now');
});

test('a refund request links to its hire and says whether it is still open', () => {
  const refunds: RefundRequest[] = [
    {
      kind: 'FEE_REFUND',
      reference: 'adj-1',
      tenantId: 't',
      relationshipId: '22222222-2222-4222-8222-222222222222',
      amountPaise: 5000,
      status: 'PENDING_PROVIDER',
      at: '2026-11-30T05:00:00Z',
      open: true,
    },
    {
      kind: 'CAPTURE_REFUND',
      reference: 'pay_7',
      tenantId: null,
      relationshipId: null,
      amountPaise: 59900,
      status: 'REFUNDED',
      at: null,
      open: false,
    },
  ];
  render(<RefundTable refunds={refunds} />);

  const rows = screen.getAllByRole('row').slice(1);
  expect(rows[0]).toHaveTextContent('Open: Waiting to be sent to the provider');
  expect(within(rows[0]).getByRole('link', { name: 'Open the hire' })).toHaveAttribute(
    'href',
    '/admin/sales/22222222-2222-4222-8222-222222222222'
  );
  expect(rows[1]).toHaveTextContent('Refunded');
  expect(rows[1]).toHaveTextContent('Not linked yet');
});
