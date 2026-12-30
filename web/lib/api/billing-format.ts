// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R007, WC186-R008, WC186-R014
// Constitutional basis: C-023, C-038, C-049, C-059, C-090

import type { BillingDocument, BillingRules, Consequence, HireBilling } from './billing-types';

/** Plain words for the figures the billing owner computed by the lifecycle policy; nothing here computes money. */

export function rupees(paise: number): string {
  return `₹${(paise / 100).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function longDate(iso: string | null | undefined): string {
  if (!iso) return 'a date we will confirm';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return 'a date we will confirm';
  return date.toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
}

const statusWords: Record<string, string> = {
  NOT_STARTED: 'Not started yet',
  ACTIVE: 'Active',
  PAUSED: 'Paused',
  SUSPENDED: 'Suspended: the renewal was not paid',
  TERMINATED: 'Ended',
  LAPSED: 'Lapsed',
};

export function statusLine(billing: HireBilling): string {
  if (billing.state === 'TERMINATING') return `Ending on ${longDate(billing.termination?.endsAt)}`;
  return statusWords[billing.state] ?? 'Not available';
}

export interface RenewalAlert {
  tone: 'info' | 'warning' | 'critical';
  title: string;
  body: string;
  payable: boolean;
}

/** The alert a customer sees ahead of a renewal, and what happens if it is not paid (lifecycle policy D-rules). */
export function renewalAlert(billing: HireBilling, canManage: boolean): RenewalAlert | null {
  const renewal = billing.renewal;
  if (!renewal) return null;
  const owner = canManage ? '' : ' Ask the account owner to pay it.';
  switch (renewal.state) {
    case 'PAYMENT_DUE': {
      const pay = renewal.order ? ` Pay ${rupees(renewal.order.amountPaise)} to keep your agent working.` : '';
      const grace =
        renewal.graceDays && renewal.graceEndsAtIfUnpaid
          ? ` If it is not paid you have ${renewal.graceDays} more days, until ${longDate(renewal.graceEndsAtIfUnpaid)}. After that your Hire is suspended and any unused credit lapses.`
          : '';
      return {
        tone: renewal.overdue ? 'critical' : 'warning',
        title: renewal.overdue
          ? `Your renewal was due on ${longDate(renewal.dueBy)}`
          : `Your renewal is due on ${longDate(renewal.dueBy)}`,
        body: `${pay}${grace}${owner}`.trim(),
        payable: canManage && renewal.order !== null,
      };
    }
    case 'GRACE':
      return {
        tone: 'critical',
        title: 'Your renewal payment is overdue',
        body: `Pay by ${longDate(renewal.graceEndsAt)}. On that date your Hire is suspended and any unused credit lapses.${owner}`,
        payable: canManage && renewal.order !== null,
      };
    case 'SUSPENDED':
      return {
        tone: 'critical',
        title: 'Your Hire is suspended',
        body: `It was suspended on ${longDate(renewal.graceEndedAt)} because the renewal was not paid, and any unused credit has lapsed. Pay the renewal to continue.${owner}`,
        payable: canManage && renewal.order !== null,
      };
    case 'FROM_CREDIT':
      return {
        tone: 'info',
        title: `Your renewal on ${longDate(renewal.renewsAt)} is covered by your credit`,
        body: 'It will be paid from the credit on your account. You do not need to do anything.',
        payable: false,
      };
    case 'PAID_FROM_CREDIT':
      return {
        tone: 'info',
        title: 'Your renewal was paid from your credit',
        body: `Your next period starts on ${longDate(renewal.nextPeriodStart)}. You do not need to do anything.`,
        payable: false,
      };
    case 'ENDING':
      return {
        tone: 'info',
        title: `Your Hire ends on ${longDate(renewal.endsAt)}`,
        body: 'It will not renew and nothing more will be charged.',
        payable: false,
      };
    default:
      return null;
  }
}

/** D3: the locked price renews unchanged; a catalogue change reaches a hire only after notice and acknowledgement. */
export function lockedPriceLines(billing: HireBilling): string[] {
  const locked = billing.lockedPrice;
  if (!locked || locked.priceInclGstPaise === null) return [];
  const rules = billing.rules;
  const lines = [
    `Your price is locked at ${rupees(locked.priceInclGstPaise)} a month, GST included. It renews at this price.`,
  ];
  if (!locked.packageOnSale)
    lines.push('This plan is no longer sold to new customers. That does not change your price or your Hire.');
  const notice = locked.notice;
  if (notice?.status === 'NOTIFIED')
    lines.push(
      `A new price of ${rupees(notice.newPricePaise)} was announced on ${longDate(notice.notifiedAt)}. It cannot apply to you before ${longDate(notice.effectiveFrom)}, and only if you acknowledge it. Until then you pay ${rupees(notice.currentPricePaise)}.`
    );
  else if (notice?.status === 'ACKNOWLEDGED')
    lines.push(
      `You acknowledged a new price of ${rupees(notice.newPricePaise)} from ${longDate(notice.effectiveFrom)}.`
    );
  else if (rules?.priceChangeNoticeDays)
    lines.push(
      `A catalogue price change would reach you only after ${rules.priceChangeNoticeDays} days' notice and your acknowledgement.`
    );
  return lines;
}

/** The refund line states only the figure the server returned; an absent figure is left for billing to confirm and never promised. */
function terminationRefundLine(consequence: Consequence): string {
  const refund = consequence.refundFeePaise;
  if (typeof refund !== 'number' || !Number.isFinite(refund))
    return 'Any refund for the days left in this period is confirmed by billing. No amount is promised here.';
  if (refund === 0) return 'No refund is made for the days left in this period.';
  return `Billing returns a refund figure of ${rupees(refund)} for this change. The amount is confirmed by billing.`;
}

/** What a change will do, before the customer confirms it. Every line states a policy rule or a computed figure. */
export function consequenceLines(consequence: Consequence): string[] {
  if (consequence.status === 'REJECTED' || consequence.status === 'BLOCKED' || consequence.status === 'UNAVAILABLE')
    return [consequence.blockedReasonText ?? 'This change is not available right now. Nothing will be changed.'];
  const rules: BillingRules = consequence.rules;
  const when = longDate(consequence.effectiveAt);
  switch (consequence.commandKind) {
    case 'TERMINATE_RELATIONSHIP': {
      if (consequence.status === 'COMPLETED') return ['This Hire has already ended.'];
      return [
        ...(consequence.alreadyScheduled ? ['You have already asked to end this Hire. Nothing changes.'] : []),
        `Your agent keeps working until ${when}, the end of the period you have paid for.`,
        'It will not renew after that.',
        terminationRefundLine(consequence),
        `You can export your evidence for ${rules.exportWindowDays} days after it ends, until ${longDate(consequence.exportAvailableUntil)}.`,
      ];
    }
    case 'PAUSE_RELATIONSHIP':
      return [
        `The unused days are credited to your next invoice: ${rupees(consequence.creditFeePaise ?? 0)}. A pause is never refunded to your card.`,
        `A pause lasts at most ${rules.pauseMaxDays} days, until ${longDate(consequence.pauseEndsAt)}. Then your agent comes back.`,
      ];
    case 'RESUME_RELATIONSHIP':
      return consequence.status === 'PENDING'
        ? [`Your agent comes back on ${when}, when the pause ends.`]
        : ['Nothing is paused, so there is nothing to resume.'];
    case 'UPGRADE_PACKAGE':
      return [
        `You pay ${rupees(consequence.proratedFeeDifferencePaise ?? 0)} now, GST included, for the days left in this period.`,
        `${consequence.targetPlan?.displayName ?? 'Your new plan'} starts at once and costs ${rupees(consequence.targetPlan?.priceInclGstPaise ?? 0)} a month from your next renewal.`,
      ];
    case 'DOWNGRADE_PACKAGE':
      return [
        consequence.status === 'PENDING'
          ? `Your plan changes to ${consequence.targetPlan?.displayName ?? 'the cheaper plan'} on ${when}, at the start of your next period.`
          : `Your plan changes to ${consequence.targetPlan?.displayName ?? 'the cheaper plan'} now.`,
        `You keep ${consequence.currentPlan?.displayName ?? 'your current plan'} until then. Nothing is charged or refunded today.`,
      ];
    default:
      return ['This change is not available right now. Nothing will be changed.'];
  }
}

export function documentTitle(document: BillingDocument): string {
  return document.documentKind === 'CREDIT_NOTE' ? 'Credit note' : 'GST tax invoice';
}
