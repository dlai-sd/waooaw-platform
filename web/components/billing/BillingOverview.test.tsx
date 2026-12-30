// covers CSA-A06-02 (plan, status, renewal and payment state are shown as billing reports them)
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R007, WC186-R014
// Constitutional basis: C-023, C-049, C-059

import { render, screen, within } from '@testing-library/react';
import { BillingOverview } from './BillingOverview';
import { billing, hire, invoice, order, overview } from './billing-test-data';

const refresh = jest.fn();
jest.mock('next/navigation', () => ({ useRouter: () => ({ refresh }) }));

describe('Billing page', () => {
  it('shows the plan with its price including GST, the status, the next renewal, the allowance used and the payment state', () => {
    render(<BillingOverview overview={overview()} />);

    const card = screen.getByRole('article', { name: 'Digital Marketing Professional' });
    expect(within(card).getByText('Starter')).toBeInTheDocument();
    expect(card).toHaveTextContent('₹599.00 a month, GST included');
    expect(within(card).getByText('Active')).toBeInTheDocument();
    expect(within(card).getAllByText('31 January 2027').length).toBeGreaterThan(0);
    expect(within(card).getByText('3 of 8 units used. 5 units left this period')).toBeInTheDocument();
    expect(within(card).getAllByText('₹599.00').length).toBeGreaterThan(0);
    expect(within(card).getByRole('button', { name: 'Pause' })).toBeInTheDocument();
  });

  it('lists each GST tax invoice and credit note with its own download, naming the invoice a credit note is against', () => {
    const credit = {
      ...invoice,
      documentId: '44444444-4444-4444-8444-444444444444',
      documentNumber: 'WAOOAW/CN/2026-27/000007',
      documentKind: 'CREDIT_NOTE' as const,
      totalPaise: 39933,
      originalDocumentId: invoice.documentId,
    };
    render(<BillingOverview overview={overview({ documents: [credit, invoice] })} />);

    const rows = screen.getAllByRole('row');
    expect(within(rows[1]).getByText('Credit note')).toBeInTheDocument();
    expect(within(rows[1]).getByText('against WAOOAW/2026-27/000042')).toBeInTheDocument();
    expect(within(rows[1]).getByText('Credit ₹399.33')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open WAOOAW/2026-27/000042' })).toHaveAttribute(
      'href',
      `/api/billing/documents/${invoice.documentId}`
    );
    expect(screen.getByRole('link', { name: 'Open WAOOAW/CN/2026-27/000007' })).toHaveAttribute(
      'href',
      '/api/billing/documents/44444444-4444-4444-8444-444444444444'
    );
  });

  it('says plainly when there is nothing yet, or when billing or invoices could not be read', () => {
    const { rerender } = render(<BillingOverview overview={overview({ hires: [], documents: [] })} />);
    expect(screen.getByText(/You have not hired an agent yet/)).toBeInTheDocument();
    expect(screen.getByText(/No invoices yet/)).toBeInTheDocument();

    rerender(
      <BillingOverview
        overview={overview({
          documentsAvailable: false,
          documents: [],
          hires: [hire({ billingAvailable: false, billing: null })],
        })}
      />
    );
    expect(screen.getByText('Billing unavailable')).toBeInTheDocument();
    expect(screen.getByText(/Billing did not answer just now/)).toBeInTheDocument();
    expect(screen.getByText(/Your invoices could not be loaded just now/)).toBeInTheDocument();
  });

  it('says billing starts when the Hire is complete instead of showing an empty plan', () => {
    render(
      <BillingOverview
        overview={overview({
          hires: [
            hire({
              relationshipState: 'ACTIVATION_PENDING',
              billing: { state: 'NOT_STARTED', rules: billing().rules },
            }),
          ],
        })}
      />
    );
    expect(
      screen.getByText(/Billing starts when your Hire of Digital Marketing Professional is complete/)
    ).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Pause' })).not.toBeInTheDocument();
  });

  it('shows the renewal alert with a pay action only to the account owner', () => {
    const due = billing({
      renewal: {
        state: 'PAYMENT_DUE',
        dueBy: '2027-01-31T00:00:00Z',
        graceDays: 7,
        graceEndsAtIfUnpaid: '2027-02-07T00:00:00Z',
        order,
        overdue: false,
      },
    });
    const { rerender } = render(<BillingOverview overview={overview({ hires: [hire({ billing: due })] })} />);
    expect(screen.getByRole('alert', { name: 'Renewal' })).toHaveTextContent('Your renewal is due on 31 January 2027');
    expect(screen.getByRole('button', { name: 'Pay renewal ₹599.00' })).toBeInTheDocument();

    rerender(
      <BillingOverview
        overview={overview({
          hires: [hire({ canManage: false, billing: { ...due, renewal: { ...due.renewal, order: null } as never } })],
        })}
      />
    );
    expect(screen.queryByRole('button', { name: /Pay renewal/ })).not.toBeInTheDocument();
    expect(screen.getByText('Only the account owner can pay, change, pause or end this plan.')).toBeInTheDocument();
  });

  it('shows the locked price plainly when the package was taken off sale', () => {
    render(
      <BillingOverview
        overview={overview({
          hires: [
            hire({
              billing: billing({
                lockedPrice: {
                  priceInclGstPaise: 59900,
                  renewalPriceInclGstPaise: 59900,
                  packageOnSale: false,
                  notice: null,
                },
              }),
            }),
          ],
        })}
      />
    );
    expect(
      screen.getByText('Your price is locked at ₹599.00 a month, GST included. It renews at this price.')
    ).toBeInTheDocument();
    expect(screen.getByText(/This plan is no longer sold to new customers/)).toBeInTheDocument();
  });

  it('shows a scheduled downgrade, a pause end, an ending Hire and its export window', () => {
    const ending = billing({
      state: 'TERMINATING',
      nextRenewalAt: null,
      termination: { endsAt: '2027-01-31T00:00:00Z', exportAvailableUntil: '2027-05-01T00:00:00Z' },
      exportWindow: { state: 'OPEN', availableUntil: '2027-05-01T00:00:00Z' },
      renewal: { state: 'ENDING', endsAt: '2027-01-31T00:00:00Z' },
      scheduledChange: {
        packageCode: 'LITE_LIVE',
        displayName: 'Lite',
        priceInclGstPaise: 29900,
        billingPeriodDays: 30,
        effectiveAt: '2027-01-31T00:00:00Z',
      },
    });
    const { rerender } = render(<BillingOverview overview={overview({ hires: [hire({ billing: ending })] })} />);
    expect(screen.getByText('Ending on 31 January 2027')).toBeInTheDocument();
    expect(screen.getByText(/nothing renews and nothing is refunded for the days left/)).toBeInTheDocument();
    expect(screen.getByText(/your plan changes to Lite at/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Export my evidence' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'End this Hire' })).not.toBeInTheDocument();

    rerender(
      <BillingOverview
        overview={overview({
          hires: [hire({ billing: billing({ state: 'PAUSED', pauseEndsAt: '2027-01-20T00:00:00Z' }) })],
        })}
      />
    );
    expect(screen.getByText(/paused until 20 January 2027/)).toBeInTheDocument();
    expect(screen.getByText('Comes back on 20 January 2027')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Resume' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'End this Hire' })).toBeInTheDocument();
  });

  it('offers no change to a suspended or ended Hire', () => {
    render(
      <BillingOverview
        overview={overview({
          hires: [
            hire({
              billing: billing({
                state: 'TERMINATED',
                exportWindow: { state: 'CLOSED', availableUntil: '2027-05-01T00:00:00Z' },
              }),
            }),
          ],
        })}
      />
    );
    expect(screen.queryByRole('button', { name: 'Pause' })).not.toBeInTheDocument();
    expect(screen.getByText(/ended on 1 May 2027, so it can no longer be exported/)).toBeInTheDocument();
  });
});
