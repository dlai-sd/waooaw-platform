// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-05, S-04
// Constitutional basis: C-023, C-049 (Honest Limitation), C-059, C-063

import type { FounderAlert } from '@/lib/api/founder';
import { type BoardState, readBoard } from '@/lib/api/founder-trials';
import { parseSwitchList } from '@/lib/founder-switches';

// What the Founder home and the Founder's alerts read. Every figure comes from a loader that already exists; a figure
// that could not be read is null and is shown as not read, never as zero.
export type OperationsCounts = { openSignals: number; blockedMessages: number; unresolvedMessages: number };

export type FounderOverview = {
  staffRequests: number | null;
  operations: OperationsCounts | null;
  moneyAlerts: number | null;
  pricingWaiting: number | null;
  trials: BoardState | null;
  switchesChanged: number | null;
};

export const SWITCH_CHANGE_DAYS = 7;

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const count = (value: unknown): number =>
  typeof value === 'number' && Number.isFinite(value) && value >= 0 ? value : 0;

export function readPendingRequests(payload: unknown): number | null {
  return isRecord(payload) && Array.isArray(payload.requests) ? payload.requests.length : null;
}

export function readOperationsCounts(payload: unknown): OperationsCounts | null {
  if (!isRecord(payload)) return null;
  if (!('openSignals' in payload || 'blockedMessages' in payload || 'unresolvedMessages' in payload)) return null;
  return {
    openSignals: count(payload.openSignals),
    blockedMessages: count(payload.blockedMessages),
    unresolvedMessages: count(payload.unresolvedMessages),
  };
}

// Money alerts are the ones the Founder acts on in Sales and money; pricing versions waiting are counted apart.
export function readAlertCounts(alerts: readonly FounderAlert[] | null): {
  moneyAlerts: number | null;
  pricingWaiting: number | null;
} {
  if (alerts === null) return { moneyAlerts: null, pricingWaiting: null };
  return {
    moneyAlerts: alerts.filter((alert) => !alert.acknowledged && alert.kind !== 'PRICING_AWAITING_AUTHORIZATION')
      .length,
    pricingWaiting: alerts.filter((alert) => alert.kind === 'PRICING_AWAITING_AUTHORIZATION').length,
  };
}

// Switches the Founder changed in the last days, read from the same list as the Feature switches page.
export function countRecentSwitchChanges(payload: unknown, now: Date, days = SWITCH_CHANGE_DAYS): number | null {
  const list = parseSwitchList(payload);
  if (!list) return null;
  const since = now.getTime() - days * 24 * 60 * 60 * 1000;
  return list.switches.filter((item) => {
    const changed = item.changedAt ? new Date(item.changedAt).getTime() : Number.NaN;
    return item.source === 'runtime' && !Number.isNaN(changed) && changed >= since;
  }).length;
}

export function readTrials(payload: unknown): BoardState | null {
  return payload === null || payload === undefined ? null : readBoard(payload);
}

export type OverviewCard = {
  id: string;
  title: string;
  count: number | null;
  sentence: string;
  href: string;
  linkLabel: string;
  tone: 'ok' | 'muted' | 'attention' | 'info';
};

const plural = (value: number, one: string, many: string) => (value === 1 ? one : many);

// One card for each thing that can need the Founder, in the order of the Founder menu.
export function overviewCards(overview: FounderOverview): OverviewCard[] {
  const { staffRequests, operations, moneyAlerts, pricingWaiting, trials, switchesChanged } = overview;
  const waiting = (value: number | null) => (value === null ? 'muted' : value > 0 ? 'attention' : 'ok');
  const trialCard: OverviewCard = {
    id: 'trials',
    title: 'Trials',
    count: trials?.kind === 'ok' ? trials.data.trialsStarted : null,
    sentence:
      trials?.kind === 'ok'
        ? 'Free trials started in the latest cohort, with what they cost and bring back.'
        : trials?.kind === 'switch-off'
          ? 'The trial board is switched off. Turn it on to see what trials cost.'
          : 'The trial figures could not be read just now.',
    href: trials?.kind === 'switch-off' ? '/founder/switches?switch=trial_founder_board_enabled' : '/founder/trials',
    linkLabel: trials?.kind === 'switch-off' ? 'Open the switch' : 'Open Trial economics',
    tone: trials?.kind === 'ok' ? 'info' : 'muted',
  };
  return [
    {
      id: 'staff-access',
      title: 'Staff access',
      count: staffRequests,
      sentence:
        staffRequests === null
          ? 'The requests could not be read just now.'
          : staffRequests === 0
            ? 'No staff request is waiting for you.'
            : `${plural(staffRequests, 'Someone is', 'People are')} waiting for you to approve or reject a staff role.`,
      href: '/founder/access',
      linkLabel: 'Decide on requests',
      tone: waiting(staffRequests),
    },
    {
      id: 'blocked-messages',
      title: 'Blocked messages',
      count: operations ? operations.blockedMessages : null,
      sentence: operations
        ? `${operations.openSignals} open ${plural(operations.openSignals, 'signal', 'signals')} and ${operations.unresolvedMessages} unresolved ${plural(operations.unresolvedMessages, 'message', 'messages')} across the platform.`
        : 'Operations could not be read just now.',
      href: '/admin/operations',
      linkLabel: 'Open Operations',
      tone: waiting(operations ? operations.blockedMessages : null),
    },
    {
      id: 'pricing',
      title: 'Pricing',
      count: pricingWaiting,
      sentence:
        pricingWaiting === null
          ? 'What waits for your authorization could not be read just now.'
          : pricingWaiting === 0
            ? 'Nothing is waiting for your authorization.'
            : `${pricingWaiting} pricing ${plural(pricingWaiting, 'version waits', 'versions wait')} for your authorization.`,
      href: '/admin/pricing',
      linkLabel: 'Review pricing',
      tone: waiting(pricingWaiting),
    },
    {
      id: 'money',
      title: 'Sales and money',
      count: moneyAlerts,
      sentence:
        moneyAlerts === null
          ? 'The money alerts could not be read just now.'
          : moneyAlerts === 0
            ? 'No failed payment, refund request or open discrepancy needs you.'
            : `${moneyAlerts} money ${plural(moneyAlerts, 'alert needs', 'alerts need')} you: a failed payment, a refund or a discrepancy.`,
      href: '/admin/sales-and-money/money',
      linkLabel: 'Open Sales and money',
      tone: waiting(moneyAlerts),
    },
    trialCard,
    {
      id: 'switches',
      title: 'Feature switches',
      count: switchesChanged,
      sentence:
        switchesChanged === null
          ? 'The switches could not be read just now.'
          : `Switches changed here in the last ${SWITCH_CHANGE_DAYS} days.`,
      href: '/founder/switches',
      linkLabel: 'Open Feature switches',
      tone: switchesChanged === null ? 'muted' : 'info',
    },
  ];
}

export type AlertLine = { id: string; text: string; href: string; linkLabel: string };

// The Founder's and staff's own alert wording: what needs them now, in plain words, each with the place to act.
export function founderAlertLines(overview: Partial<FounderOverview>): AlertLine[] {
  const lines: AlertLine[] = [];
  const { staffRequests, operations, moneyAlerts, pricingWaiting } = overview;
  if (staffRequests)
    lines.push({
      id: 'staff-access',
      text: `${staffRequests} staff access ${plural(staffRequests, 'request is', 'requests are')} waiting for your decision.`,
      href: '/founder/access',
      linkLabel: 'Decide on requests',
    });
  if (pricingWaiting)
    lines.push({
      id: 'pricing',
      text: `${pricingWaiting} pricing ${plural(pricingWaiting, 'version waits', 'versions wait')} for your authorization.`,
      href: '/admin/pricing',
      linkLabel: 'Review pricing',
    });
  if (moneyAlerts)
    lines.push({
      id: 'money',
      text: `${moneyAlerts} money ${plural(moneyAlerts, 'alert needs', 'alerts need')} you: a failed payment, a refund or a discrepancy.`,
      href: '/admin/sales-and-money/money',
      linkLabel: 'Open Sales and money',
    });
  if (operations && operations.blockedMessages > 0)
    lines.push({
      id: 'blocked',
      text: `${operations.blockedMessages} ${plural(operations.blockedMessages, 'message is', 'messages are')} blocked and waiting for someone to look.`,
      href: '/admin/operations',
      linkLabel: 'Open Operations',
    });
  if (operations && operations.unresolvedMessages > 0)
    lines.push({
      id: 'unresolved',
      text: `${operations.unresolvedMessages} ${plural(operations.unresolvedMessages, 'message is', 'messages are')} not resolved yet.`,
      href: '/admin/operations',
      linkLabel: 'Open Operations',
    });
  return lines;
}
