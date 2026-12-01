// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-05
// Constitutional basis: C-023, C-059, C-063, C-088

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { couponPackagesFixture, fakeResponse, versionFixture, versionId } from '@/lib/pricing-admin-test-data';
import { formSpecs } from '@/lib/pricing-forms';
import { DraftForm } from './DraftForm';

const originalFetch = global.fetch;

afterEach(() => {
  global.fetch = originalFetch;
});

function type(label: string | RegExp, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

test('a budget draft is created with rupees converted to paise and the owner subject key', async () => {
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(201, versionFixture({ kind: 'BUDGET' })));
  const onSaved = jest.fn();
  render(<DraftForm draft={null} onSaved={onSaved} spec={formSpecs.BUDGET} />);

  type('Budget scope', 'SIMULATION');
  type('Scope reference', 'demo');
  type('Maximum (INR)', '50');
  type('Reason for the change (optional)', 'Raise cap');
  fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));

  await waitFor(() => expect(onSaved).toHaveBeenCalled());
  const [url, init] = jest.mocked(global.fetch).mock.calls[0];
  expect(url).toBe('/api/admin/pricing/drafts');
  expect(JSON.parse(String(init?.body))).toEqual({
    schemaVersion: '1.0',
    kind: 'BUDGET',
    subjectKey: 'budget:SIMULATION|demo',
    body: { scope: 'SIMULATION', ref: 'demo', maximumPaise: 5000 },
    reason: 'Raise cap',
  });
  expect(screen.getByRole('status')).toHaveTextContent('Draft created.');
});

test('invalid fields are named, described and announced and nothing is sent', () => {
  global.fetch = jest.fn();
  render(<DraftForm draft={null} onSaved={jest.fn()} spec={formSpecs.RATE} />);

  fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));

  const field = screen.getByLabelText('Thread identifier');
  expect(field).toHaveAttribute('aria-invalid', 'true');
  expect(field).toHaveAccessibleDescription('Thread identifier is required.');
  expect(screen.getByRole('alert')).toHaveTextContent('Some fields need attention');
  expect(global.fetch).not.toHaveBeenCalled();
});

test('an existing draft is edited in place with its version tag', async () => {
  const draft = versionFixture({
    kind: 'COUPON',
    body: {
      code: 'WELCOME',
      agentType: 'dma',
      agentVersion: 'v3',
      percent: 10,
      capPaise: 10000,
      expiresAt: '2027-01-01T00:00:00.000Z',
      reason: 'Goodwill',
      maxRedemptions: 5,
    },
  });
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(200, draft));
  render(<DraftForm draft={draft} onSaved={jest.fn()} spec={formSpecs.COUPON} />);

  expect(screen.getByLabelText('Coupon code (capital letters and digits)')).toHaveValue('WELCOME');
  expect(screen.getByLabelText('Expires at (UTC)')).toHaveValue('2027-01-01T00:00');
  type('Discount cap (INR)', '120');
  fireEvent.click(screen.getByRole('button', { name: 'Save draft' }));

  await waitFor(() => expect(global.fetch).toHaveBeenCalled());
  const [url, init] = jest.mocked(global.fetch).mock.calls[0];
  expect(url).toBe(`/api/admin/pricing/drafts/${versionId}`);
  expect(init?.method).toBe('PUT');
  expect(JSON.parse(String(init?.body))).toMatchObject({
    expectedVersion: '2:DRAFT:abcdef0123456789',
    body: { capPaise: 12000 },
  });
});

test('a version that is no longer editable starts a new draft from its values', async () => {
  global.fetch = jest.fn().mockResolvedValue(fakeResponse(201, versionFixture()));
  const effective = versionFixture({
    state: 'EFFECTIVE',
    body: {
      threadId: 'llm',
      provider: 'p',
      unit: 'tok',
      rawCostPaise: 3,
      fxBufferPct: 1,
      opsOverheadPct: 1,
      riskPremiumPct: 1,
    },
  });
  render(<DraftForm draft={effective} onSaved={jest.fn()} spec={formSpecs.RATE} />);

  fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));

  await waitFor(() => expect(global.fetch).toHaveBeenCalled());
  expect(jest.mocked(global.fetch).mock.calls[0][1]?.method).toBe('POST');
});

test('an owner rejection is shown with its violations', async () => {
  global.fetch = jest.fn().mockResolvedValue(
    fakeResponse(422, {
      code: 'PRICING_DRAFT_INVALID',
      violations: [{ code: 'X', path: 'body.rawCostPaise', message: 'Must be positive.' }],
    })
  );
  const onSaved = jest.fn();
  render(
    <DraftForm
      draft={null}
      onSaved={onSaved}
      seedBody={{
        threadId: 'llm',
        provider: 'p',
        unit: 'tok',
        rawCostPaise: 0,
        fxBufferPct: 1,
        opsOverheadPct: 1,
        riskPremiumPct: 1,
      }}
      spec={formSpecs.RATE}
    />
  );

  fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));

  expect(await screen.findByRole('alert')).toHaveTextContent('body.rawCostPaise: Must be positive.');
  expect(onSaved).not.toHaveBeenCalled();
});

const PERCENT = 'Percent off (whole number) (optional)';
const AMOUNT = 'Amount off (INR) (optional)';

function fillCoupon(percent: string) {
  type('Coupon code (capital letters and digits)', 'WELCOME');
  type('Agent type', 'dma');
  type('Agent version', 'v3');
  type(PERCENT, percent);
  type('Discount cap (INR)', '5000');
  type('Expires at (UTC)', '2027-01-01T00:00');
  type('Goodwill reason', 'Goodwill');
  type('Maximum redemptions', '5');
}

describe('coupon form fed by the effective packages', () => {
  test('agent type and version are drop-downs of what can be discounted', () => {
    render(
      <DraftForm couponPackages={couponPackagesFixture} draft={null} onSaved={jest.fn()} spec={formSpecs.COUPON} />
    );

    const optionsOf = (label: string) =>
      within(screen.getByLabelText(label))
        .getAllByRole('option')
        .map((option) => option.textContent);
    expect(screen.getByLabelText('Agent type').tagName).toBe('SELECT');
    expect(optionsOf('Agent type')).toEqual(['Choose', 'dma', 'seo']);
    expect(optionsOf('Agent version')).toEqual(['Choose']);

    type('Agent type', 'dma');
    expect(optionsOf('Agent version')).toEqual(['Choose', 'v3', 'v4']);
    type('Agent version', 'v4');
    type('Agent type', 'seo');
    expect(screen.getByLabelText('Agent version')).toHaveValue('v1');
  });

  test('the highest workable discount is stated next to the percent field', () => {
    render(
      <DraftForm couponPackages={couponPackagesFixture} draft={null} onSaved={jest.fn()} spec={formSpecs.COUPON} />
    );

    expect(screen.getByLabelText(PERCENT)).toHaveAccessibleDescription(
      'Choose an agent type and version to see the highest workable discount.'
    );
    type('Agent type', 'dma');
    type('Agent version', 'v3');

    expect(screen.getByLabelText(PERCENT)).toHaveAccessibleDescription(
      'Highest workable discount: 88% or INR 1,590.60 of the INR 1,800.00 price. The cost floor is INR 177.46.'
    );
  });

  test('a discount above the highest workable one is refused in the form with the reason', () => {
    global.fetch = jest.fn();
    render(
      <DraftForm couponPackages={couponPackagesFixture} draft={null} onSaved={jest.fn()} spec={formSpecs.COUPON} />
    );

    fillCoupon('100');
    const percent = screen.getByLabelText(PERCENT);
    expect(percent).toHaveAttribute('aria-invalid', 'true');
    expect(percent).toHaveAccessibleDescription(
      /A 100% discount takes the price of package STARTER below its cost floor of INR 177\.46/
    );
    expect(percent).toHaveAccessibleDescription(/The highest workable discount is 88% \(INR 1,590\.60\)/);

    fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));
    expect(global.fetch).not.toHaveBeenCalled();
  });

  test('the highest workable discount itself is sent and a cap that keeps the price above the floor is honoured', async () => {
    global.fetch = jest.fn().mockResolvedValue(fakeResponse(201, versionFixture({ kind: 'COUPON' })));
    const onSaved = jest.fn();
    render(<DraftForm couponPackages={couponPackagesFixture} draft={null} onSaved={onSaved} spec={formSpecs.COUPON} />);

    fillCoupon('88');
    expect(screen.getByLabelText(PERCENT)).not.toHaveAttribute('aria-invalid');
    fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));
    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(JSON.parse(String(jest.mocked(global.fetch).mock.calls[0][1]?.body)).body).toMatchObject({
      agentType: 'dma',
      agentVersion: 'v3',
      percent: 88,
    });

    type(PERCENT, '100');
    type('Discount cap (INR)', '1000');
    expect(screen.getByLabelText(PERCENT)).not.toHaveAttribute('aria-invalid');
  });

  test('an amount above the highest workable amount is refused', () => {
    render(
      <DraftForm couponPackages={couponPackagesFixture} draft={null} onSaved={jest.fn()} spec={formSpecs.COUPON} />
    );

    type('Agent type', 'dma');
    type('Agent version', 'v3');
    type(AMOUNT, '1590.61');
    expect(screen.getByLabelText(AMOUNT)).toHaveAccessibleDescription(
      /An amount off of INR 1,590\.61 takes the price of package STARTER below its cost floor/
    );
    type(AMOUNT, '1590.60');
    expect(screen.getByLabelText(AMOUNT)).not.toHaveAttribute('aria-invalid');
  });

  test('without effective packages the form says why and offers nothing to choose', () => {
    const { rerender } = render(
      <DraftForm couponPackages={[]} draft={null} onSaved={jest.fn()} spec={formSpecs.COUPON} />
    );
    expect(screen.getByRole('alert')).toHaveTextContent('No package is effective yet');
    rerender(<DraftForm couponPackages={null} draft={null} onSaved={jest.fn()} spec={formSpecs.COUPON} />);
    expect(screen.getByRole('alert')).toHaveTextContent('could not be loaded');
  });
});
