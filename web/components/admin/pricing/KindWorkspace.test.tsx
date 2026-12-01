// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-05
// Constitutional basis: C-023, C-059, C-063, C-088

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { couponPackagesFixture, fakeResponse, versionFixture, versionId } from '@/lib/pricing-admin-test-data';
import { savePendingStepUp } from '@/lib/step-up-resume';
import { KindWorkspace } from './KindWorkspace';

jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));

let mockQuery = '';
jest.mock('next/navigation', () => ({ useSearchParams: () => new URLSearchParams(mockQuery) }));

const originalFetch = global.fetch;
const rateBody = {
  threadId: 'llm',
  provider: 'p',
  unit: 'token',
  rawCostPaise: 3,
  fxBufferPct: 1,
  opsOverheadPct: 1,
  riskPremiumPct: 1,
};

afterEach(() => {
  global.fetch = originalFetch;
  mockQuery = '';
});

test('an empty kind invites a new draft and offers no form or workflow until asked', () => {
  render(<KindWorkspace isFounder={false} kind="RATE" versions={[]} />);

  expect(screen.getByText(/No versions yet/)).toBeInTheDocument();
  expect(screen.queryByRole('form', { name: 'Thread rate draft' })).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'New draft' }));

  expect(screen.getByRole('form', { name: 'Thread rate draft' })).toBeInTheDocument();
  expect(screen.queryByRole('region', { name: /Workflow/ })).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Thread rate' }));
  expect(screen.getByRole('button', { name: 'New draft' })).toBeInTheDocument();
});

test('the coupon workspace hands the effective packages to its form', () => {
  render(<KindWorkspace couponPackages={couponPackagesFixture} isFounder kind="COUPON" versions={[]} />);

  fireEvent.click(screen.getByRole('button', { name: 'New draft' }));

  const agentType = screen.getByLabelText('Agent type');
  expect(agentType.tagName).toBe('SELECT');
  expect(within(agentType).getByRole('option', { name: 'seo' })).toBeInTheDocument();
});

test('an effective version is read only and a new version starts from its values', () => {
  const effective = versionFixture({
    state: 'EFFECTIVE',
    seed: true,
    body: rateBody,
    effectiveFrom: '2026-11-01T00:00:00Z',
  });
  render(<KindWorkspace isFounder kind="RATE" versions={[effective]} />);

  expect(screen.getByRole('rowheader', { name: 'thread:llm (seed)' })).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Open thread:llm version 2' }));

  expect(screen.queryByRole('form', { name: 'Thread rate draft' })).toBeNull();
  expect(screen.getByRole('list', { name: 'Progress' })).toBeInTheDocument();
  expect(screen.getByText('Billing unit').nextElementSibling).toHaveTextContent('token');
  fireEvent.click(screen.getByRole('button', { name: 'New version from this' }));

  expect(screen.getByLabelText('Thread identifier')).toHaveValue('llm');
  expect(screen.getByRole('button', { name: 'Create draft' })).toBeInTheDocument();
});

test('a saved draft joins the list, opens on its own page and shows its workflow', async () => {
  const created = versionFixture({ versionNo: 1, body: rateBody });
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(201, created));
  render(<KindWorkspace isFounder={false} kind="RATE" versions={[]} />);

  fireEvent.click(screen.getByRole('button', { name: 'New draft' }));
  for (const [label, value] of Object.entries({
    'Thread identifier': 'llm',
    Provider: 'p',
    'Billing unit': 'token',
    'Raw cost per unit (paise)': '3',
    'Currency buffer (%)': '1',
    'Operations overhead (%)': '1',
    'Risk premium (%)': '1',
  })) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
  }
  fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));

  expect(await screen.findByRole('region', { name: 'Workflow for version 1' })).toBeInTheDocument();
  expect(screen.getByRole('form', { name: 'Thread rate draft' })).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Save draft' })).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Thread rate' }));
  const table = within(screen.getByRole('table', { name: 'Thread rate versions' }));
  expect(table.getByText('DRAFT')).toBeInTheDocument();
});

test('a workflow change is shown on the version page and in the list', async () => {
  const draft = versionFixture({ body: rateBody });
  const discarded = { ...draft, state: 'DISCARDED' };
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(200, discarded));
  render(<KindWorkspace isFounder kind="RATE" versions={[draft]} />);

  fireEvent.click(screen.getByRole('button', { name: 'Open thread:llm version 2' }));
  fireEvent.change(screen.getByLabelText('Reason for discarding'), { target: { value: 'wrong' } });
  fireEvent.click(screen.getByRole('button', { name: 'Discard' }));

  await waitFor(() => expect(screen.getByText(/was discarded/)).toBeInTheDocument());
  fireEvent.click(screen.getByRole('button', { name: 'Thread rate' }));
  expect(screen.getByRole('table', { name: 'Thread rate versions' })).toHaveTextContent('DISCARDED');
  expect(screen.getAllByRole('row')).toHaveLength(2);
  expect(jest.mocked(global.fetch).mock.calls[0][0]).toBe(`/api/admin/pricing/drafts/${versionId}/discard`);
});

test('coming back from the Google step-up reopens the version and its Authorize dialog', async () => {
  const submitted = versionFixture({ state: 'SUBMITTED', body: rateBody });
  savePendingStepUp(`pricing.authorize.${versionId}`, { versionId, effectiveFrom: '' });
  render(<KindWorkspace isFounder kind="RATE" versions={[submitted]} />);

  expect(await screen.findByRole('dialog')).toBeInTheDocument();
  expect(screen.getByText(/signed in with extra security/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'New draft' })).toBeNull();
  window.sessionStorage.clear();
});

test('a link from the Founder waiting list opens that version with the Authorize dialog open', async () => {
  window.sessionStorage.clear();
  mockQuery = `authorize=${versionId}`;
  const other = versionFixture({ versionId: 'other-version', subjectKey: 'thread:other', state: 'SUBMITTED' });
  render(
    <KindWorkspace isFounder kind="RATE" versions={[other, versionFixture({ state: 'SUBMITTED', body: rateBody })]} />
  );

  expect(await screen.findByRole('dialog')).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: /thread:llm · version 2/ })).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'New draft' })).toBeNull();
});

test('a waiting-list link for a version that is no longer there, or no longer submitted, opens no dialog', () => {
  window.sessionStorage.clear();
  mockQuery = 'authorize=00000000-0000-4000-8000-000000000000';
  const { unmount } = render(
    <KindWorkspace isFounder kind="RATE" versions={[versionFixture({ state: 'SUBMITTED', body: rateBody })]} />
  );
  expect(screen.getByRole('button', { name: 'New draft' })).toBeInTheDocument();
  unmount();

  mockQuery = `authorize=${versionId}`;
  render(<KindWorkspace isFounder kind="RATE" versions={[versionFixture({ state: 'EFFECTIVE', body: rateBody })]} />);
  expect(screen.queryByRole('dialog')).toBeNull();
});

test('with nothing remembered the list stays the first view', () => {
  window.sessionStorage.clear();
  render(<KindWorkspace isFounder kind="RATE" versions={[versionFixture({ state: 'SUBMITTED', body: rateBody })]} />);

  expect(screen.getByRole('button', { name: 'New draft' })).toBeInTheDocument();
  expect(screen.queryByRole('dialog')).toBeNull();
});
