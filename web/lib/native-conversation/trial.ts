// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.1, §6.2, §6.3, §6.4, §6.6, §6.8 (WC220-R031, WC220-R032, WC220-R033, WC220-R034, WC220-R035)
// Constitutional basis: C-001, C-059, C-101

import { type StoryData, readStoryBody } from './trial-outputs';

// The trial facts are the Business Platform's own answers, not part of the outputs response:
//   GET employment/relationships/{id}/trial-status   days left, the end date, the one step to hire, retention
//   GET employment/relationships/{id}/trial-story    "what we did together", around day 10 and at the end
//   GET employment/relationships/{hireId}/hire-start the hire start date, as the payment provider confirmed it
//   GET employment/relationships/{hireId}/hire-plan  the plan waiting for the owner's confirmation turn
// Days and dates are billing's: nothing here computes one (R031). With the Founder switch off each answers `{switchOn: false}` and
// every reader then returns nothing, so the delivered behaviour is unchanged. Unknown fields are ignored.

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown): string => (typeof value === 'string' ? value : '');
const whole = (value: unknown): number | null => (typeof value === 'number' && Number.isFinite(value) ? value : null);

export type HireStep = { offered: boolean; reason: string; plainMessage: string; fromTrialId: string };
export type Retention = {
  retainUntil: string;
  retentionDays: number | null;
  state: string;
  // The owner may come back and hire before retainUntil.
  canReturn: boolean;
  offerApplies: boolean;
  plainMessage: string;
};
export type TrialState = 'ACTIVE' | 'EXPIRED' | 'CONVERTED' | '';
export type TrialStatus = {
  trialId: string;
  status: TrialState;
  billingReadable: boolean;
  startedAt: string;
  endsAt: string;
  // The end date as a day in India time, billing's word for it.
  endsOn: string;
  daysLeft: number | null;
  hireStep: HireStep;
  retention: Retention | null;
};
export type TrialStory = {
  available: boolean;
  phase: 'DAY_10' | 'END' | '';
  daysLeft: number | null;
  endsAt: string;
  hireStep: HireStep | null;
  story: StoryData | null;
};
export type OfferDisclosure = {
  ruleKey: string;
  appliesIf: string;
  statedDays: number | null;
  applies: boolean | null;
};
export type HireStart = {
  available: boolean;
  hireStartedAt: string;
  hireStartedOn: string;
  // PROVIDER, or SERVER_FALLBACK when only our own clock could stamp it; the Founder board reports the fallback.
  source: string;
  fromTrial: boolean;
  offer: OfferDisclosure | null;
  plainMessage: string;
};
export type HirePlan = {
  trialHire: boolean;
  relationshipState: string;
  readyToConfirm: boolean;
  goalText: string;
  planDigest: string;
  confirmed: boolean;
  plainMessage: string;
};

// Everything the page knows about the trial and the hire, each part null when the server did not say (switch off, unreadable).
export type NativeTrialFacts = {
  status: TrialStatus | null;
  story: TrialStory | null;
  hireStart: HireStart | null;
  hirePlan: HirePlan | null;
};
export const noTrialFacts: NativeTrialFacts = { status: null, story: null, hireStart: null, hirePlan: null };

function readHireStep(value: unknown): HireStep | null {
  if (!isRecord(value)) return null;
  return {
    offered: value.offered === true,
    reason: text(value.reason),
    plainMessage: text(value.plainMessage),
    fromTrialId: text(value.fromTrialId),
  };
}

function readRetention(value: unknown): Retention | null {
  if (!isRecord(value)) return null;
  return {
    retainUntil: text(value.retainUntil),
    retentionDays: whole(value.retentionDays),
    state: text(value.state),
    canReturn: value.canReturn === true,
    offerApplies: value.offerApplies === true,
    plainMessage: text(value.plainMessage),
  };
}

const switchedOn = (json: unknown): json is Record<string, unknown> => isRecord(json) && json.switchOn === true;

export function readTrialStatus(json: unknown): TrialStatus | null {
  if (!switchedOn(json) || !isRecord(json.trial)) return null;
  const trial = json.trial;
  const status = text(trial.status).toUpperCase();
  return {
    trialId: text(trial.trialId),
    status: status === 'ACTIVE' || status === 'EXPIRED' || status === 'CONVERTED' ? status : '',
    billingReadable: trial.billingReadable === true,
    startedAt: text(trial.startedAt),
    endsAt: text(trial.endsAt),
    endsOn: text(trial.endsOn),
    daysLeft: whole(trial.daysLeft),
    hireStep: readHireStep(trial.hireStep) ?? { offered: false, reason: '', plainMessage: '', fromTrialId: '' },
    retention: readRetention(trial.retention),
  };
}

export function readTrialStory(json: unknown): TrialStory | null {
  if (!switchedOn(json)) return null;
  const phase = text(json.phase).toUpperCase();
  return {
    available: json.available === true,
    phase: phase === 'DAY_10' || phase === 'END' ? phase : '',
    daysLeft: whole(json.daysLeft),
    endsAt: text(json.endsAt),
    hireStep: readHireStep(json.hireStep),
    story: json.available === true ? readStoryBody(json.story) : null,
  };
}

function readOffer(value: unknown): OfferDisclosure | null {
  const raw = isRecord(value) && isRecord(value.offerDisclosure) ? value.offerDisclosure : value;
  if (!isRecord(raw) || typeof raw.ruleKey !== 'string') return null;
  return {
    ruleKey: raw.ruleKey,
    appliesIf: text(raw.appliesIf),
    statedDays: whole(raw.statedDays),
    applies: typeof raw.applies === 'boolean' ? raw.applies : null,
  };
}

export function readHireStart(json: unknown): HireStart | null {
  if (!switchedOn(json) || !isRecord(json.hireStart)) return null;
  const start = json.hireStart;
  return {
    available: start.available === true,
    hireStartedAt: text(start.hireStartedAt),
    hireStartedOn: text(start.hireStartedOn),
    source: text(start.source),
    fromTrial: start.fromTrial === true,
    offer: readOffer(start.offerDisclosure),
    plainMessage: text(start.plainMessage),
  };
}

export function readHirePlan(json: unknown): HirePlan | null {
  if (!switchedOn(json) || !isRecord(json.plan)) return null;
  const plan = json.plan;
  const goal = isRecord(plan.goal) ? text(plan.goal.goal) : text(plan.goal);
  return {
    trialHire: plan.trialHire === true,
    relationshipState: text(plan.relationshipState),
    readyToConfirm: plan.readyToConfirm === true,
    goalText: goal,
    planDigest: text(plan.planDigest),
    confirmed: plan.confirmed === true,
    plainMessage: text(plan.plainMessage),
  };
}

export const CONFIRM_PHRASE = 'CONFIRM_PLAN';
export type ConfirmOutcome =
  | 'CONFIRMED'
  | 'ALREADY_CONFIRMED'
  | 'NOT_A_TRIAL_HIRE'
  | 'PAYMENT_NOT_CONFIRMED_YET'
  | 'NO_PROPOSED_GOAL'
  | 'CONFIRMATION_INVALID'
  | 'PLAN_DIGEST_MISMATCH'
  | 'UNKNOWN';
const OUTCOMES: readonly ConfirmOutcome[] = [
  'CONFIRMED',
  'ALREADY_CONFIRMED',
  'NOT_A_TRIAL_HIRE',
  'PAYMENT_NOT_CONFIRMED_YET',
  'NO_PROPOSED_GOAL',
  'CONFIRMATION_INVALID',
  'PLAN_DIGEST_MISMATCH',
];

// The answer of the confirmation: 200, 404 or 409 each carry `{ result: { outcome, plainMessage } }`.
export function readConfirmOutcome(json: unknown): { outcome: ConfirmOutcome; plainMessage: string } {
  const result = isRecord(json) && isRecord(json.result) ? json.result : {};
  const outcome = OUTCOMES.find((item) => item === result.outcome) ?? 'UNKNOWN';
  return { outcome, plainMessage: text(result.plainMessage) };
}

export const confirmed = (outcome: ConfirmOutcome) => outcome === 'CONFIRMED' || outcome === 'ALREADY_CONFIRMED';

const typePattern = /^[A-Z][A-Z0-9_]{0,63}$/;
const versionPattern = /^\d+\.\d+\.\d+$/;
const slugPattern = /^[a-z0-9][a-z0-9-]{0,80}$/;
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export type HireDefaults = { professionalType: string; professionalVersion: string; slug: string };

// The one path to hire is the delivered hire page, linked to this trial. It is offered only when the server says the step is
// offered, and built only from parts that match the delivered patterns, never taken as a free link from an answer.
export function hireHref(step: HireStep | null, defaults: HireDefaults | undefined): string | null {
  if (!step || !step.offered || !defaults) return null;
  if (
    !typePattern.test(defaults.professionalType) ||
    !versionPattern.test(defaults.professionalVersion) ||
    !slugPattern.test(defaults.slug)
  )
    return null;
  const query = new URLSearchParams({
    professionalType: defaults.professionalType,
    version: defaults.professionalVersion,
    intent: 'hire',
  });
  if (uuidPattern.test(step.fromTrialId)) query.set('fromTrial', step.fromTrialId);
  return `/marketplace/${defaults.slug}?${query.toString()}`;
}

// A date from the server shown in the reader's language; anything that is not a date is shown as the server sent it.
export function formatDay(value: string, locale: string): string {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(locale, {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  }).format(date);
}

// The trial-story answer and the trial-status answer each carry the step to hire; the more recent word wins, the story's first.
export function currentHireStep(facts: NativeTrialFacts): HireStep | null {
  return facts.story?.hireStep ?? facts.status?.hireStep ?? null;
}
