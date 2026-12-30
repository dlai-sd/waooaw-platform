// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S11 (M05-A01..A05, A13, ADD-18, ADD-19, ADD-20)
// Constitutional basis: C-001, C-023, C-059

// Presentation of what the professional already concluded and the server already recorded. It never reasons: it does not
// decide what is meaningful, what a proposal means, or what a metric implies. It filters, groups and orders by fields the
// server supplies, and it fences pending work when authority is stopped, paused or revoked.

// HALTED is work that was authorised but ended without completing (failed or halted); it is never shown as executed.
export const LIFECYCLE_STATES = ['PROPOSED', 'AUTHORISED', 'EXECUTED', 'MEASURED', 'HALTED'] as const;
export type LifecycleState = (typeof LIFECYCLE_STATES)[number];

export const CONCLUSIONS = ['MATERIAL', 'NO_ACTION'] as const;
export type Conclusion = (typeof CONCLUSIONS)[number];

// The server's own classification of how consequential an item is; the web only orders by it (ADD-19).
export const ATTENTION_CLASSES = ['DECISION', 'OUTCOME', 'LOG'] as const;
export type AttentionClass = (typeof ATTENTION_CLASSES)[number];

export type StandingAuthorityState = 'ACTIVE' | 'PAUSED' | 'REVOKED' | 'UNKNOWN';

export type ProactiveOutcomeInput = {
  outcomeId: string;
  // Stable identity of the triggering event as the server recorded it; repeats collapse to one item.
  dedupeKey: string;
  revision?: number;
  conclusion: Conclusion;
  // Optional: a source that does not classify attention leaves it out and nothing is invented.
  attentionClass?: AttentionClass;
  // A decision of the customer is waiting on this item (from the server's own decision state).
  decisionPending?: boolean;
  lifecycle: LifecycleState;
  title: string;
  summary: string;
  evidenceRefs: string[];
  occurredAt: string;
  // The exact subject for discussion, decision or correction.
  subjectRef?: string;
  // Whether the owner's existing in-app alert for this finding was found. Absent means the alerts could not be read, and nothing is implied.
  notice?: OwnerNotice;
};

export type OwnerNotice = { state: 'ALERTED'; readState: string; occurredAt: string } | { state: 'NOT_ALERTED' };

export type ProactiveItem = ProactiveOutcomeInput & {
  // Pending work (proposed or authorised) is fenced when authority no longer allows it; a fenced item cannot be decided here.
  fenced: boolean;
};

export type ProactiveDelivery =
  | { source: 'UNAVAILABLE'; reason?: 'NO_SNAPSHOT' | 'ORIGIN_NOT_PROJECTED' }
  // alertsChecked: the customer's own alert inbox was read, so each item says whether an alert exists for it.
  | { source: 'OUTCOMES'; outcomes: ProactiveOutcomeInput[]; alertsChecked?: boolean };

export type ProactiveContext = {
  relationshipStopped: boolean;
  authority: StandingAuthorityState;
};

const attentionRank: Record<AttentionClass, number> = { DECISION: 0, OUTCOME: 1, LOG: 2 };
// Decision-pending first, then the server's class where it gave one, then recency.
const rank = (item: ProactiveOutcomeInput) =>
  item.decisionPending
    ? 0
    : item.attentionClass === undefined
      ? 1
      : attentionRank[item.attentionClass] + (item.attentionClass === 'DECISION' ? 0 : 1);

export function isFenced(context: ProactiveContext): boolean {
  return context.relationshipStopped || context.authority === 'PAUSED' || context.authority === 'REVOKED';
}

// Reaches the customer once (one item per dedupeKey, highest revision wins), only when grounded (at least one evidence
// reference) and meaningful (the professional concluded MATERIAL), and never as a raw log in the attention list.
export function presentProactive(
  outcomes: ProactiveOutcomeInput[],
  context: ProactiveContext
): { attention: ProactiveItem[]; logs: ProactiveItem[] } {
  const latest = new Map<string, ProactiveOutcomeInput>();
  for (const outcome of outcomes) {
    if (outcome.conclusion !== 'MATERIAL' || outcome.evidenceRefs.length === 0) continue;
    const seen = latest.get(outcome.dedupeKey);
    if (!seen || (outcome.revision ?? 0) > (seen.revision ?? 0)) latest.set(outcome.dedupeKey, outcome);
  }
  const fence = isFenced(context);
  const items = [...latest.values()]
    .map(
      (outcome): ProactiveItem => ({
        ...outcome,
        fenced: fence && (outcome.lifecycle === 'PROPOSED' || outcome.lifecycle === 'AUTHORISED'),
      })
    )
    .sort((left, right) => rank(left) - rank(right) || right.occurredAt.localeCompare(left.occurredAt));
  return {
    attention: items.filter((item) => item.attentionClass !== 'LOG'),
    logs: items.filter((item) => item.attentionClass === 'LOG'),
  };
}
