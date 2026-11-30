// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011
// Constitutional basis: C-023, C-049, C-059, C-063

import { render, screen, within } from '@testing-library/react';
import type { FounderHire, HireDetail } from '@/lib/api/founder';
import { SaleDetail } from './SaleDetail';
import { SalesTable } from './SalesTable';

const hire = (overrides: Partial<FounderHire> = {}): FounderHire => ({
  tenantId: '11111111-1111-4111-8111-111111111111',
  relationshipId: '22222222-2222-4222-8222-222222222222',
  customer: { name: 'Asha Rao', customerId: 'aaaaaaaa-1111-4111-8111-111111111111' },
  agentType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
  plan: {
    versionId: 'v1',
    packageCode: 'STARTER_LIVE',
    displayName: 'Digital Marketing Starter',
    pricePaise: 59900,
    billingPeriodDays: 30,
  },
  hiredAt: '2026-11-25T08:00:00Z',
  periodStart: '2026-11-25T08:00:00Z',
  periodEnd: '2026-12-25T08:00:00Z',
  feePaidPaise: 59900,
  paymentState: 'PAID',
  renewalState: 'PAID_UP',
  graceUntil: null,
  agentState: 'WORKING',
  invoices: 1,
  invoicedPaise: 59900,
  creditNotes: 0,
  ...overrides,
});

test('two customers each get their own row with name, organisation, plan, price and the three states', () => {
  const second = hire({
    relationshipId: '33333333-3333-4333-8333-333333333333',
    customer: { name: null, customerId: 'bbbbbbbb-2222-4222-8222-222222222222' },
    feePaidPaise: 0,
    paymentState: 'NO_CHARGE',
    renewalState: 'IN_GRACE',
    graceUntil: '2026-12-02T00:00:00Z',
    agentState: 'SUSPENDED',
  });
  render(<SalesTable hires={[hire(), second]} />);

  const rows = within(screen.getByRole('table', { name: 'Hires' }))
    .getAllByRole('row')
    .slice(1);
  expect(rows).toHaveLength(2);
  expect(rows[0]).toHaveTextContent('Asha Rao');
  expect(rows[0]).toHaveTextContent('Digital Marketing Starter');
  expect(rows[0]).toHaveTextContent('INR 599.00');
  expect(rows[0]).toHaveTextContent('Paid');
  expect(rows[0]).toHaveTextContent('Paid up');
  expect(rows[0]).toHaveTextContent('Working');
  expect(rows[1]).toHaveTextContent('Customer bbbbbbbb');
  expect(rows[1]).not.toHaveTextContent('Asha');
  expect(rows[1]).toHaveTextContent('INR 0.00 (list INR 599.00)');
  expect(rows[1]).toHaveTextContent('No charge (coupon)');
  expect(rows[1]).toHaveTextContent('In grace: unpaid until 2026-12-02');
  expect(rows[1]).toHaveTextContent('Suspended');
  expect(within(rows[1]).getByRole('link', { name: 'Open the hire of Customer bbbbbbbb' })).toHaveAttribute(
    'href',
    '/admin/sales/33333333-3333-4333-8333-333333333333'
  );
});

test('with no hire the page says a row appears once a customer pays', () => {
  render(<SalesTable hires={[]} />);

  expect(screen.getByText(/No hire yet/)).toBeInTheDocument();
  expect(screen.queryByRole('table')).toBeNull();
});

test('a customer with no recorded name is shown by reference, never left blank', () => {
  render(
    <SalesTable hires={[hire({ customer: { name: null, customerId: 'cccccccc-3333-4333-8333-333333333333' } })]} />
  );

  expect(screen.getByRole('rowheader')).toHaveTextContent('Customer cccccccc');
});

test('with no name and no reference the row still says so', () => {
  render(<SalesTable hires={[hire({ customer: { name: null, customerId: null } })]} />);

  expect(screen.getByRole('rowheader')).toHaveTextContent('Customer not recorded');
});

test('an opened hire shows its invoices and events, newest first', () => {
  const detail: HireDetail = {
    hire: hire(),
    invoices: [
      {
        documentId: 'd1',
        documentKind: 'TAX_INVOICE',
        documentNumber: 'WAOOAW/2026-27/000001',
        issuedAt: '2026-11-25T08:01:00Z',
        totalPaise: 59900,
        billToName: 'Acme Bakery Pvt Ltd',
      },
    ],
    events: [
      { kind: 'DOCUMENT', at: '2026-11-25T08:01:00Z', amountPaise: 59900, detail: 'TAX_INVOICE WAOOAW/2026-27/000001' },
      { kind: 'PAYMENT', at: '2026-11-25T08:00:00Z', amountPaise: null, detail: 'ACTIVATED' },
    ],
  };
  render(<SaleDetail detail={detail} />);

  const invoices = within(screen.getByRole('table', { name: 'Invoices' }));
  expect(invoices.getByRole('rowheader')).toHaveTextContent('WAOOAW/2026-27/000001');
  expect(invoices.getByText('Acme Bakery Pvt Ltd')).toBeInTheDocument();
  const events = within(screen.getByRole('region', { name: 'Events' })).getAllByRole('listitem');
  expect(events[0]).toHaveTextContent('Tax document');
  expect(events[1]).toHaveTextContent('Payment, ACTIVATED');
  expect(screen.getByText('INR 599.00 a period, including GST')).toBeInTheDocument();
});

test('a hire with no invoice says so', () => {
  render(<SaleDetail detail={{ hire: hire(), invoices: [], events: [] }} />);

  expect(screen.getByText('No tax document was issued for this hire.')).toBeInTheDocument();
  expect(screen.getByText('Nothing is recorded yet.')).toBeInTheDocument();
});
