// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R024, WC220-R026, WC220-R060)
// Constitutional basis: C-001, C-059, C-101

import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { type Recommendation, list, readRecommendation, strings, text, wordOnly, words } from './trial-outputs';

// GOALS and PROFILE are declarations too (pack 9 section 6.7): this file only reads them, and says nothing when a declaration is
// absent, so the panels can show an honest waiting state. Unknown fields are ignored, and the earlier field names are still read.
// No figure or name is written here (R047, R064).

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const num = (value: unknown, fallback = 0): number =>
  typeof value === 'number' && Number.isFinite(value) ? value : fallback;

// A goal is judged by reasoning over what can be seen today and explained in words (D14): no range, no likelihood figure, no
// slider. The fit is one of five closed words, drawn in the owner's language, and a figure in a fit field is dropped (R024).
const GOAL_FITS = ['FAIRLY_SURE', 'POSSIBLE', 'A_STRETCH', 'NOT_REALISTIC_YET', 'NOT_ENOUGH_TO_SAY'] as const;
export type GoalFit = (typeof GOAL_FITS)[number];
const LEVERS = ['PACKAGE_UNITS', 'TIME', 'CONNECTION', 'FACT'] as const;
export type GoalLever = (typeof LEVERS)[number];

export type GoalReason = { text: string; evidenceRef: string };
export type GoalAssumption = { id: string; text: string; pieceId: string | null };
export type GoalChange = { lever: GoalLever | ''; text: string };
export type GoalQuestion = { pieceId: string | null; text: string; skippable: boolean };
export type GoalCard = {
  goalId: string;
  text: string;
  by: string;
  now: string;
  fit: GoalFit | '';
  // The fit in the declaration's own words, when it carries none with a digit.
  fitWord: string;
  // True when there is not enough to give a fit yet: the card then says what I can see, what I need, the question and a first step.
  thin: boolean;
  reasons: GoalReason[];
  assumptions: GoalAssumption[];
  changes: GoalChange[];
  steps: string[];
  question: GoalQuestion | null;
  benchmarkNote: string;
  needs: string[];
  quote: string;
  reframe: string;
  confirmed: boolean;
};
export type GoalsData = {
  goals: GoalCard[];
  examples: string[];
  stage: string;
  emptyTitle: string;
  emptyHint: string;
  confirmationText: string;
  nextQuestion: string;
  benchmarkNote: string;
};

const closed = <T extends string>(allowed: readonly T[], value: unknown): T | '' => {
  const key = text(value)
    .trim()
    .toUpperCase()
    .replace(/[\s-]+/g, '_');
  return allowed.find((item) => item === key) ?? '';
};

export function readGoals(declaration: OutputDeclaration | undefined): GoalsData | null {
  if (!declaration || !Array.isArray(declaration.data.goals)) return null;
  const data = declaration.data;
  const goals = list(data.goals).flatMap((raw): GoalCard[] => {
    if (!isRecord(raw) || typeof raw.goalId !== 'string') return [];
    const target = isRecord(raw.target) ? raw.target : {};
    const status = text(raw.status ?? raw.state).toUpperCase();
    const fit = closed(GOAL_FITS, raw.fit);
    const fitWord = wordOnly(text(raw.fitWord));
    const reasons = list(raw.reasons).flatMap((item): GoalReason[] =>
      isRecord(item) && text(item.text) && text(item.evidenceRef)
        ? [{ text: text(item.text), evidenceRef: text(item.evidenceRef) }]
        : []
    );
    const assumptions = list(raw.assumptions).flatMap((item): GoalAssumption[] =>
      isRecord(item) && text(item.id) && text(item.text)
        ? [{ id: text(item.id), text: text(item.text), pieceId: text(item.pieceId) || null }]
        : []
    );
    const changes = list(raw.whatWouldChange).flatMap((item): GoalChange[] =>
      isRecord(item) && text(item.text) ? [{ lever: closed(LEVERS, item.lever), text: text(item.text) }] : []
    );
    const steps = list(raw.firstSteps).flatMap((item): string[] => (words(item) ? [words(item)] : []));
    const asked = isRecord(raw.question) ? raw.question : null;
    const earlier = asked ? '' : words(raw.oneQuestion ?? raw.question ?? raw.narrowingQuestion);
    const question: GoalQuestion | null = asked
      ? text(asked.text)
        ? { pieceId: text(asked.pieceId) || null, text: text(asked.text), skippable: asked.skippable === true }
        : null
      : earlier
        ? { pieceId: null, text: earlier, skippable: false }
        : null;
    return [
      {
        goalId: raw.goalId,
        text: text(raw.text ?? target.text, raw.goalId),
        by: words(raw.byWhen ?? raw.by),
        now: words(raw.whereNow ?? raw.now),
        fit,
        fitWord,
        thin: fit === 'NOT_ENOUGH_TO_SAY',
        reasons,
        assumptions,
        changes,
        steps,
        question,
        benchmarkNote: words(raw.benchmarkNote),
        needs: Array.isArray(raw.needs)
          ? strings(raw.needs)
          : typeof raw.needs === 'string' && raw.needs
            ? [raw.needs]
            : [],
        quote: isRecord(raw.evidence) ? text(raw.evidence.quote) : '',
        reframe: words(raw.reframe),
        confirmed: status === 'CONFIRMED',
      },
    ];
  });
  const empty = isRecord(data.empty) ? data.empty : {};
  return {
    goals,
    examples: strings(empty.examples ?? data.examples),
    stage: text(data.stage).toUpperCase(),
    emptyTitle: text(empty.title),
    emptyHint: text(empty.hint),
    confirmationText: isRecord(data.confirmation) ? text(data.confirmation.text) : '',
    nextQuestion: words(data.nextQuestion),
    benchmarkNote: words(data.benchmarkNote),
  };
}

// The GOALS declaration at stage CONFIRMED with at least one goal is what the Business Platform reads as "goals confirmed".
export const goalsAreConfirmed = (goals: GoalsData | null): boolean =>
  !!goals && goals.stage === 'CONFIRMED' && goals.goals.length > 0;

export type Signal = {
  signalId: string;
  name: string;
  // The reading as a range on the 0 to 5 scale; a signal not read yet spans the whole scale.
  low: number;
  high: number;
  mode: 'out' | 'in' | 'conn';
  locked: boolean;
  evidence: string;
  source: string;
  upside: string;
  estimate: string;
};
export type Dimension = {
  dimId: string;
  name: string;
  tool: string;
  rated: boolean;
  low: number;
  high: number;
  word: string;
  hueIndex: number;
  leak: boolean;
  outside: number;
  inside: number;
  signals: Signal[];
};
export type ProfileData = {
  // NOT_READY, READY_TO_RUN or READY; absent (an older declaration) reads as READY.
  state: string;
  intro: string;
  requirements: { key: string; text: string; met: boolean }[];
  level: { low: number; high: number; of: number; word: string; confidence: string } | null;
  dimensions: Dimension[];
  leakText: string;
  recommendation: Recommendation | null;
  calibrationText: string;
  benchmarkNote: string;
  // The two meters, in words, when the declaration carries them (R024).
  meters: { knowing: { raw: string; word: string } | null; likely: string };
  // What I cannot see yet, in plain words, and the one question that would help most (R064).
  limits: string[];
  question: string;
};

const modeOf = (value: unknown): Signal['mode'] => {
  const mode = text(value).toUpperCase();
  return mode === 'INSIDE' || mode === 'IN' ? 'in' : mode === 'CONNECTED' ? 'conn' : 'out';
};

export function readProfile(declaration: OutputDeclaration | undefined): ProfileData | null {
  if (!declaration || !Array.isArray(declaration.data.dimensions)) return null;
  const data = declaration.data;
  const leakDimension = isRecord(data.leak) ? text(data.leak.dimensionId) : '';
  const dimensions = list(data.dimensions).flatMap((raw, index): Dimension[] => {
    if (!isRecord(raw)) return [];
    const dimId = text(raw.dimensionId ?? raw.dimId);
    if (!dimId) return [];
    const signals = list(raw.signals).flatMap((item): Signal[] => {
      if (!isRecord(item) || typeof item.signalId !== 'string') return [];
      const mode = modeOf(item.mode);
      const rating = isRecord(item.rating) ? item.rating : null;
      const low = rating ? num(rating.low) : typeof item.rating === 'number' ? num(item.rating) : 0;
      const high = rating ? num(rating.high, low) : typeof item.rating === 'number' ? low : 5;
      const locked = mode === 'in';
      return [
        {
          signalId: item.signalId,
          name: text(item.label ?? item.name, item.signalId),
          low: Math.min(5, Math.max(0, low)),
          high: Math.min(5, Math.max(0, high)),
          mode,
          locked,
          evidence: text(item.readText ?? item.evidence),
          source: [text(item.source), text(item.asOf)].filter(Boolean).join(' · '),
          upside: text(item.lift ?? item.upside),
          estimate: locked ? words(item.rating) : '',
        },
      ];
    });
    const rating = isRecord(raw.rating) ? raw.rating : null;
    const counts = isRecord(raw.evidenceCounts) ? raw.evidenceCounts : null;
    const outside = counts
      ? num(counts.outside) + num(counts.connected)
      : signals.filter((signal) => !signal.locked).length;
    return [
      {
        dimId,
        name: text(raw.name, dimId),
        tool: text(raw.tool),
        rated: rating !== null,
        low: rating ? num(rating.low) : 0,
        high: rating ? num(rating.high, num(rating.low)) : 0,
        word: text(raw.ratingText ?? (rating ? rating.words : undefined) ?? raw.word),
        hueIndex: Math.min(7, Math.max(1, Math.floor(num(raw.hueIndex)) || (index % 7) + 1)),
        leak: raw.isLeak === true || raw.leak === true || (leakDimension !== '' && leakDimension === dimId),
        outside,
        inside: counts ? num(counts.inside) : signals.filter((signal) => signal.locked).length,
        signals,
      },
    ];
  });
  const levelRaw = isRecord(data.level) ? data.level : null;
  const level = levelRaw
    ? {
        low: num(levelRaw.low),
        high: num(levelRaw.high, num(levelRaw.low)),
        of: num(levelRaw.scaleMax ?? levelRaw.of, 5),
        word: text(levelRaw.words ?? levelRaw.word),
        confidence: wordOnly(text(levelRaw.confidenceWord)),
      }
    : null;
  const recommendation = readRecommendation(data.recommendation);
  const metersRaw = isRecord(data.meters) ? data.meters : {};
  const knowing = metersRaw.knowing ?? data.knowing;
  const knowingRaw = isRecord(knowing) ? text(knowing.meter) : text(knowing);
  const likelyValue = isRecord(metersRaw.likely) ? metersRaw.likely.word : (metersRaw.likely ?? data.likelihoodWord);
  return {
    state: text(data.state).toUpperCase(),
    intro: text(data.intro ?? (isRecord(data.recommendation) ? data.recommendation.summary : undefined)),
    requirements: list(data.requirements).flatMap((item) =>
      isRecord(item) && typeof item.text === 'string'
        ? [{ key: text(item.key, item.text), text: item.text, met: item.met === true }]
        : []
    ),
    level,
    dimensions,
    leakText: isRecord(data.leak) ? text(data.leak.text) : '',
    recommendation,
    calibrationText: text(data.calibrationText),
    benchmarkNote: words(data.benchmarkNote) || recommendation?.benchmarkNote || '',
    meters: {
      knowing: knowingRaw ? { raw: knowingRaw, word: isRecord(knowing) ? text(knowing.word) : '' } : null,
      likely: wordOnly(text(likelyValue)),
    },
    limits: strings(data.limits),
    question: text(data.question),
  };
}

// The first declared output of the named kind, or else the first that carries the named field; the kind or the field, not a
// component name, says what it is (R047).
export function findCarrying(
  outputs: readonly OutputDeclaration[],
  field: string,
  kind?: string
): OutputDeclaration | undefined {
  return (
    (kind ? outputs.find((output) => output.componentKind === kind && Array.isArray(output.data[field])) : undefined) ??
    outputs.find((output) => Array.isArray(output.data[field]))
  );
}

export function plainFallback(declaration: OutputDeclaration | undefined): string[] {
  return (declaration?.fallback ?? []).flatMap((block) => (block.data?.text ? [block.data.text] : []));
}
