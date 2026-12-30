// covers CSA-A03-01 (the end date shown is the server's effective date)
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006, WC186-R014
// Constitutional basis: C-023, C-038, C-049, C-059, C-090

import { billing, order, rules, starter } from '@/components/billing/billing-test-data';
import type { Consequence } from './billing-types';
import { consequenceLines, longDate, lockedPriceLines, renewalAlert, rupees, statusLine } from './billing-format';

describe('plain-word figures', () => {
  it('writes rupees with Indian grouping and dates in UTC words', () => {
    expect(rupees(59900)).toBe('₹599.00');
    expect(rupees(119900)).toBe('₹1,199.00');
    expect(longDate('2027-01-31T00:00:00Z')).toBe('31 January 2027');
    expect(longDate(null)).toBe('a date we will confirm');
    expect(longDate('not a date')).toBe('a date we will confirm');
  });

  it('names every status in words', () => {
    expect(statusLine(billing())).toBe('Active');
    expect(statusLine(billing({ state: 'SUSPENDED' }))).toBe('Suspended: the renewal was not paid');
    expect(
      statusLine(
        billing({
          state: 'TERMINATING',
          termination: { endsAt: '2027-01-31T00:00:00Z', exportAvailableUntil: '2027-05-01T00:00:00Z' },
        })
      )
    ).toBe('Ending on 31 January 2027');
  });
});

describe('the consequence a customer reads before confirming', () => {
  const base = { rules, status: 'PENDING' } as const;

  it('terminate keeps service to the period end, refunds nothing mid-period and names the export window', () => {
    const lines = consequenceLines({
      ...base,
      commandKind: 'TERMINATE_RELATIONSHIP',
      effectiveAt: '2027-01-31T00:00:00Z',
      refundFeePaise: 0,
      exportAvailableUntil: '2027-05-01T00:00:00Z',
    });
    expect(lines).toEqual([
      'Your agent keeps working until 31 January 2027, the end of the period you have paid for.',
      'It will not renew after that.',
      'No refund is made for the days left in this period.',
      'You can export your evidence for 90 days after it ends, until 1 May 2027.',
    ]);
  });

  it('terminate shows the server refund figure as returned, and never promises one when it is absent (CSA-A03-03, P06-05)', () => {
    const terminate = { ...base, commandKind: 'TERMINATE_RELATIONSHIP', effectiveAt: '2027-01-31T00:00:00Z' } as const;
    const shown = consequenceLines({ ...terminate, refundFeePaise: 12345 });
    expect(shown).toContain(
      'Billing returns a refund figure of ₹123.45 for this change. The amount is confirmed by billing.'
    );
    const unknown = consequenceLines(terminate);
    expect(unknown).toContain(
      'Any refund for the days left in this period is confirmed by billing. No amount is promised here.'
    );
    expect(unknown.join(' ')).not.toMatch(/No refund is made/);
  });

  it('terminate says so when ending was already asked for, or the Hire already ended', () => {
    const scheduled = consequenceLines({
      ...base,
      commandKind: 'TERMINATE_RELATIONSHIP',
      alreadyScheduled: true,
      effectiveAt: '2027-01-31T00:00:00Z',
    });
    expect(scheduled[0]).toBe('You have already asked to end this Hire. Nothing changes.');
    expect(consequenceLines({ ...base, status: 'COMPLETED', commandKind: 'TERMINATE_RELATIONSHIP' })).toEqual([
      'This Hire has already ended.',
    ]);
  });

  it('pause credits the unused days to the next invoice to the paise and never to the card', () => {
    const lines = consequenceLines({
      ...base,
      status: 'COMPLETED',
      commandKind: 'PAUSE_RELATIONSHIP',
      creditFeePaise: 39933,
      pauseEndsAt: '2027-01-31T00:00:00Z',
    });
    expect(lines[0]).toBe(
      'The unused days are credited to your next invoice: ₹399.33. A pause is never refunded to your card.'
    );
    expect(lines[1]).toBe('A pause lasts at most 30 days, until 31 January 2027. Then your agent comes back.');
  });

  it('upgrade is charged pro rata at once and a downgrade waits for the next period', () => {
    const upgrade = consequenceLines({
      ...base,
      status: 'COMPLETED',
      commandKind: 'UPGRADE_PACKAGE',
      proratedFeeDifferencePaise: 40000,
      currentPlan: starter,
      targetPlan: { ...starter, packageCode: 'GROWTH_LIVE', displayName: 'Growth', priceInclGstPaise: 119900 },
    });
    expect(upgrade).toEqual([
      'You pay ₹400.00 now, GST included, for the days left in this period.',
      'Growth starts at once and costs ₹1,199.00 a month from your next renewal.',
    ]);
    const downgrade = consequenceLines({
      ...base,
      commandKind: 'DOWNGRADE_PACKAGE',
      effectiveAt: '2027-01-31T00:00:00Z',
      currentPlan: starter,
      targetPlan: { ...starter, displayName: 'Lite', priceInclGstPaise: 29900 },
    });
    expect(downgrade).toEqual([
      'Your plan changes to Lite on 31 January 2027, at the start of your next period.',
      'You keep Starter until then. Nothing is charged or refunded today.',
    ]);
  });

  it('resume and refusals never leave the customer without words', () => {
    expect(
      consequenceLines({ ...base, commandKind: 'RESUME_RELATIONSHIP', effectiveAt: '2027-01-20T00:00:00Z' })[0]
    ).toBe('Your agent comes back on 20 January 2027, when the pause ends.');
    expect(consequenceLines({ ...base, status: 'COMPLETED', commandKind: 'RESUME_RELATIONSHIP' })).toEqual([
      'Nothing is paused, so there is nothing to resume.',
    ]);
    const refused: Consequence = {
      ...base,
      status: 'REJECTED',
      commandKind: 'PAUSE_RELATIONSHIP',
      blockedReasonText: 'Your plan is not running right now.',
    };
    expect(consequenceLines(refused)).toEqual(['Your plan is not running right now.']);
    expect(consequenceLines({ ...refused, blockedReasonText: undefined })[0]).toContain('Nothing will be changed');
    expect(consequenceLines({ ...base, commandKind: 'SOMETHING_ELSE' })[0]).toContain('not available');
  });
});

describe('the renewal alert', () => {
  it('warns ahead of a renewal with the amount, the grace end and what stops on that date', () => {
    const alert = renewalAlert(
      billing({
        renewal: {
          state: 'PAYMENT_DUE',
          dueBy: '2027-01-31T00:00:00Z',
          graceDays: 7,
          graceEndsAtIfUnpaid: '2027-02-07T00:00:00Z',
          order,
          overdue: false,
        },
      }),
      true
    );
    expect(alert).toMatchObject({ tone: 'warning', title: 'Your renewal is due on 31 January 2027', payable: true });
    expect(alert?.body).toBe(
      'Pay ₹599.00 to keep your agent working. If it is not paid you have 7 more days, until 7 February 2027. After that your Hire is suspended and any unused credit lapses.'
    );
  });

  it('shows the grace end date and what stops on it once the renewal is overdue', () => {
    const alert = renewalAlert(
      billing({
        renewal: {
          state: 'GRACE',
          graceEndsAt: '2027-02-08T00:00:00Z',
          stopsOn: 'SUSPENSION_AND_CREDIT_LAPSES',
          order,
        },
      }),
      true
    );
    expect(alert).toMatchObject({ tone: 'critical', payable: true });
    expect(alert?.body).toContain(
      'Pay by 8 February 2027. On that date your Hire is suspended and any unused credit lapses.'
    );
  });

  it('keeps a suspended Hire payable and a renewal from credit free of any step', () => {
    expect(
      renewalAlert(billing({ renewal: { state: 'SUSPENDED', graceEndedAt: '2027-02-08T00:00:00Z', order } }), true)
    ).toMatchObject({
      tone: 'critical',
      payable: true,
      title: 'Your Hire is suspended',
    });
    const credit = renewalAlert(
      billing({
        renewal: {
          state: 'FROM_CREDIT',
          renewsAt: '2027-01-31T00:00:00Z',
          pricePaise: 59900,
          creditPaise: 59900,
          amountDuePaise: 0,
        },
      }),
      true
    );
    expect(credit).toMatchObject({ tone: 'info', payable: false });
    expect(credit?.body).toBe('It will be paid from the credit on your account. You do not need to do anything.');
    expect(
      renewalAlert(
        billing({ renewal: { state: 'PAID_FROM_CREDIT', nextPeriodStart: '2027-01-31T00:00:00Z', feePaidPaise: 0 } }),
        true
      )?.title
    ).toBe('Your renewal was paid from your credit');
    expect(renewalAlert(billing({ renewal: { state: 'ENDING', endsAt: '2027-01-31T00:00:00Z' } }), true)?.body).toBe(
      'It will not renew and nothing more will be charged.'
    );
  });

  it('shows no pay action to someone who is not the account owner, and nothing when there is nothing to say', () => {
    const due = billing({
      renewal: {
        state: 'PAYMENT_DUE',
        dueBy: '2027-01-31T00:00:00Z',
        graceDays: null,
        graceEndsAtIfUnpaid: null,
        order,
        overdue: true,
      },
    });
    const alert = renewalAlert(due, false);
    expect(alert).toMatchObject({ tone: 'critical', payable: false, title: 'Your renewal was due on 31 January 2027' });
    expect(alert?.body).toContain('Ask the account owner to pay it.');
    expect(renewalAlert(billing(), true)).toBeNull();
    expect(renewalAlert(billing({ renewal: undefined }), true)).toBeNull();
    expect(
      renewalAlert(
        billing({ renewal: { state: 'PAID', nextPeriodStart: '2027-01-31T00:00:00Z', feePaidPaise: 59900 } }),
        true
      )
    ).toBeNull();
  });
});

describe('the locked price (policy D3)', () => {
  it('says the price is kept when the package is taken off sale', () => {
    const lines = lockedPriceLines(
      billing({
        lockedPrice: { priceInclGstPaise: 59900, renewalPriceInclGstPaise: 59900, packageOnSale: false, notice: null },
      })
    );
    expect(lines).toEqual([
      'Your price is locked at ₹599.00 a month, GST included. It renews at this price.',
      'This plan is no longer sold to new customers. That does not change your price or your Hire.',
      "A catalogue price change would reach you only after 30 days' notice and your acknowledgement.",
    ]);
  });

  it('explains a announced price change and an acknowledged one', () => {
    const notified = lockedPriceLines(
      billing({
        lockedPrice: {
          priceInclGstPaise: 59900,
          renewalPriceInclGstPaise: 59900,
          packageOnSale: true,
          notice: {
            status: 'NOTIFIED',
            currentPricePaise: 59900,
            newPricePaise: 119900,
            notifiedAt: '2027-01-21T00:00:00Z',
            effectiveFrom: '2027-02-20T00:00:00Z',
          },
        },
      })
    );
    expect(notified[1]).toBe(
      'A new price of ₹1,199.00 was announced on 21 January 2027. It cannot apply to you before 20 February 2027, and only if you acknowledge it. Until then you pay ₹599.00.'
    );
    const acknowledged = lockedPriceLines(
      billing({
        lockedPrice: {
          priceInclGstPaise: 59900,
          renewalPriceInclGstPaise: 119900,
          packageOnSale: true,
          notice: {
            status: 'ACKNOWLEDGED',
            currentPricePaise: 59900,
            newPricePaise: 119900,
            notifiedAt: '2027-01-21T00:00:00Z',
            effectiveFrom: '2027-02-20T00:00:00Z',
          },
        },
      })
    );
    expect(acknowledged[1]).toBe('You acknowledged a new price of ₹1,199.00 from 20 February 2027.');
    expect(lockedPriceLines(billing({ lockedPrice: undefined }))).toEqual([]);
  });
});
