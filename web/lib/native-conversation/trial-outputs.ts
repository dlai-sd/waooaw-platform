// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7; ai-native-trial-end-hire-and-handoff-build-pack.md §6.3 (WC220-R029, WC220-R030, WC220-R032)
// Constitutional basis: C-001, C-059, C-101

import type { OutputDeclaration } from '@/lib/puzzle/declaration';

// The PLAN and PREVIEW kinds (pack 9 section 6.7) and the story are read here. This file only reads them: an unknown field is
// ignored, an unsupported kind version reads as null so the caller shows the declaration's own fallback, and no figure or name is
// written here (R047, R064). The owner-facing fit is a word, never a number (R024, D14). The earlier names `PLAN_WITH_RANGE` and
// `needsFromYou` are still read, so an older declaration keeps drawing; its range and likelihood fields are no longer drawn.

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
export const text = (value: unknown, fallback = ''): string => (typeof value === 'string' ? value : fallback);
export const list = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);
export const strings = (value: unknown): string[] =>
  list(value).filter((item): item is string => typeof item === 'string' && item.length > 0);
// A string, or the `text` of an object that wraps it ({ text }, { words }).
export const words = (value: unknown): string =>
  typeof value === 'string' ? value : isRecord(value) ? text(value.text ?? value.words) : '';

export function titleOf(declaration: OutputDeclaration, fallback: string): string {
  return declaration.title?.text || fallback;
}

// A word that carries a digit is not a word the owner may read as a likelihood: it is dropped (R024).
export function wordOnly(value: string): string {
  return /\d/.test(value) ? '' : value;
}

export type WordKey = 'notSure' | 'possible' | 'fairlySure' | 'verySure' | 'stretch' | 'notRealistic' | 'takingShape';
const WORD_KEYS: Record<string, WordKey> = {
  NOT_ENOUGH_TO_SAY: 'takingShape',
  NOT_SURE_YET: 'notSure',
  POSSIBLE: 'possible',
  FAIRLY_SURE: 'fairlySure',
  VERY_SURE: 'verySure',
  A_STRETCH: 'stretch',
  STRETCH: 'stretch',
  NOT_REALISTIC_YET: 'notRealistic',
};
export function likelihoodKey(raw: string): WordKey | null {
  return (
    WORD_KEYS[
      raw
        .trim()
        .toUpperCase()
        .replace(/[\s-]+/g, '_')
    ] ?? null
  );
}

export type KnowingStep = 0 | 1 | 2 | 3;
const KNOWING: Record<string, KnowingStep> = { JUST_STARTED: 0, SOME: 1, WELL: 2, VERY_WELL: 3 };
export function knowingStep(raw: string): KnowingStep | null {
  return (
    KNOWING[
      raw
        .trim()
        .toUpperCase()
        .replace(/[\s-]+/g, '_')
    ] ?? null
  );
}

// ---- The recommendation object, inside PROFILE and PLAN: words only; names and prices come from the pricing source ----

export type PackageFit = {
  packageCode: string;
  displayName: string;
  priceInclGstPaise: number | null;
  fitWord: string;
  fitText: string;
  coverageText: string;
  pick: boolean;
  // The reasons for this package's fit, in words (judged by reasoning, never a figure).
  why: string[];
};
export type Recommendation = {
  packages: PackageFit[];
  why: string[];
  tooSmallText: string;
  disclaimer: string;
  // The one-line note that a starting point came from similar businesses; the declaration's own words.
  benchmarkNote: string;
};

export function readRecommendation(raw: unknown): Recommendation | null {
  if (!isRecord(raw)) return null;
  const picked = text(raw.recommendedCode);
  const packages = list(raw.fits ?? raw.packages).flatMap((item): PackageFit[] =>
    isRecord(item) && typeof item.packageCode === 'string'
      ? [
          {
            packageCode: item.packageCode,
            displayName: text(item.name ?? item.displayName, item.packageCode),
            priceInclGstPaise: null,
            fitWord: wordOnly(text(item.fitWord)),
            fitText: wordOnly(text(item.fitText)),
            coverageText: text(item.coverageText),
            pick: item.isPick === true || item.pick === true || (picked !== '' && item.packageCode === picked),
            why: strings(item.why),
          },
        ]
      : []
  );
  return {
    packages,
    why: strings(raw.why),
    tooSmallText: raw.tooSmall === true ? text(raw.tooSmallText) : '',
    disclaimer: text(raw.disclaimer),
    benchmarkNote: words(raw.benchmarkNote),
  };
}

// ---- PLAN: "Our 90 days" ----

export type TrackLevel = 'ACTING' | 'WATCHING' | 'OFF';
export type PlanTrack = {
  trackRef: string;
  // The point target of a track is its profile dimension (pack 9 section 6.7).
  targetId: string;
  label: string;
  level: TrackLevel;
  levelText: string;
  reasonText: string;
  needs: string[];
};
export type PlanMonth = { key: string; month: string; monthIndex: number; seasonText: string };
export type PlanData = {
  title: string;
  labelText: string;
  goalLine: string;
  horizon: string;
  calibrationText: string;
  tracks: PlanTrack[];
  curve: PlanMonth[];
  needsFromUs: string[];
  levers: string[];
  recommendation: Recommendation | null;
  benchmarkNote: string;
  digest: string;
  // The server says the plan is a proposal until the owner confirms it in the conversation (R029).
  proposal: boolean;
};

const trackLevel = (value: unknown): TrackLevel => {
  const level = text(value).toUpperCase();
  return level === 'ACTING' || level === 'WATCHING' ? level : 'OFF';
};
const humanise = (ref: string) =>
  ref
    .replace(/^TRACK_/, '')
    .replace(/_/g, ' ')
    .toLowerCase();

export function readPlan(declaration: OutputDeclaration | undefined): PlanData | null {
  if (
    !declaration ||
    (declaration.componentKind !== 'PLAN' && declaration.componentKind !== 'PLAN_WITH_RANGE') ||
    declaration.kindVersion !== 1
  )
    return null;
  const data = declaration.data;
  const tracks = list(data.tracks).flatMap((raw): PlanTrack[] =>
    isRecord(raw) && typeof raw.trackRef === 'string'
      ? [
          {
            trackRef: raw.trackRef,
            targetId: text(raw.dimensionId, raw.trackRef),
            label: text(raw.label ?? raw.stageName ?? raw.name, humanise(raw.trackRef)),
            level: trackLevel(raw.level),
            levelText: text(raw.levelText),
            reasonText: text(raw.reasonText ?? raw.note ?? raw.reason),
            needs: strings(raw.needs),
          },
        ]
      : []
  );
  // A declaration that carries only goals is the goals view; the plan needs at least one of its own fields.
  if (!tracks.length && typeof data.goalLine !== 'string' && !list(data.needsFromUs ?? data.needsFromYou).length)
    return null;
  const curve = list(data.curve).flatMap((raw, index): PlanMonth[] => {
    if (!isRecord(raw)) return [];
    const monthIndex = typeof raw.monthIndex === 'number' ? raw.monthIndex : index + 1;
    const month = text(raw.month);
    return [
      { key: `${monthIndex}-${month}`, month, monthIndex, seasonText: text(raw.seasonText ?? raw.word ?? raw.label) },
    ];
  });
  const levers = list(data.levers).flatMap((raw): string[] => {
    if (typeof raw === 'string') return [raw];
    return isRecord(raw) && (typeof raw.label === 'string' || typeof raw.text === 'string')
      ? [text(raw.label ?? raw.text)]
      : [];
  });
  const recommendation = readRecommendation(data.recommendation);
  return {
    title: titleOf(declaration, ''),
    labelText: text(data.labelText),
    goalLine: text(data.goalLine),
    horizon: words(data.horizon),
    calibrationText: text(data.calibrationText),
    tracks,
    curve,
    needsFromUs: strings(data.needsFromUs ?? data.needsFromYou),
    levers,
    recommendation,
    benchmarkNote: words(data.benchmarkNote) || recommendation?.benchmarkNote || '',
    digest: text(data.digest ?? data.planDigest),
    proposal: !['APPROVED', 'LIVE', 'MEASURED', 'CONFIRMED'].includes(text(declaration.state).toUpperCase()),
  };
}

// ---- PREVIEW: the first week, as a preview ----

export type PreviewDay = {
  key: string;
  day: number;
  date: string;
  channelLabel: string;
  themeText: string;
  itemId: string;
};
export type PreviewDraft = {
  itemId: string;
  day: number;
  channelLabel: string;
  title: string;
  text: string;
  claimsCheck: string;
  fitCheck: string;
  learnedFromUs: string[];
};
export type PreviewData = {
  title: string;
  labelText: string;
  week: PreviewDay[];
  drafts: PreviewDraft[];
  learned: string[];
};

export function readPreview(declaration: OutputDeclaration | undefined): PreviewData | null {
  if (!declaration || declaration.componentKind !== 'PREVIEW' || declaration.kindVersion !== 1) return null;
  const data = declaration.data;
  const week = list(data.week).flatMap((raw, index): PreviewDay[] => {
    if (!isRecord(raw)) return [];
    const day = typeof raw.day === 'number' ? raw.day : index + 1;
    return [
      {
        key: `d${day}-${index}`,
        day,
        date: text(raw.date),
        channelLabel: text(raw.channelLabel ?? raw.channel).replace(/_/g, ' '),
        themeText: text(raw.themeText),
        itemId: text(raw.itemId),
      },
    ];
  });
  const drafts = list(data.drafts).flatMap((raw, index): PreviewDraft[] =>
    isRecord(raw) && typeof raw.itemId === 'string'
      ? [
          {
            itemId: raw.itemId,
            day: typeof raw.day === 'number' ? raw.day : index + 1,
            channelLabel: text(raw.channelLabel ?? raw.channel).replace(/_/g, ' '),
            title: text(raw.title),
            text: text(raw.text),
            claimsCheck: text(raw.claimsCheck),
            fitCheck: text(raw.fitCheck),
            learnedFromUs: strings(raw.learnedFromUs),
          },
        ]
      : []
  );
  if (!week.length && !drafts.length) return null;
  return {
    title: titleOf(declaration, ''),
    labelText: text(data.labelText),
    week,
    drafts,
    learned: strings(data.learned),
  };
}

// ---- STORY: what we did together (the declaration, or the body of the trial-story answer) ----

export type StoryLine = { kind: string; text: string; evidenceRef: string };
export type StoryData = {
  title: string;
  lines: StoryLine[];
  next: string[];
  limits: string[];
  sources: { label: string; asOf: string }[];
  waiting: boolean;
};

// Evidence First: a line with no evidence reference is not shown, as the server would refuse it (R032).
export function readStoryBody(raw: unknown, title = ''): StoryData | null {
  if (!isRecord(raw) || raw.componentKind !== 'STORY') return null;
  const data = isRecord(raw.data) ? raw.data : {};
  const lines = list(data.lines).flatMap((item): StoryLine[] =>
    isRecord(item) && typeof item.text === 'string' && typeof item.evidenceRef === 'string' && item.evidenceRef
      ? [{ kind: text(item.kind), text: item.text, evidenceRef: item.evidenceRef }]
      : []
  );
  const next = list(data.next).flatMap((item): string[] => {
    if (typeof item === 'string') return [item];
    return isRecord(item) && typeof item.text === 'string' ? [item.text] : [];
  });
  const sources = list(raw.sources).flatMap((item): { label: string; asOf: string }[] =>
    isRecord(item) && typeof item.label === 'string' ? [{ label: item.label, asOf: text(item.asOf) }] : []
  );
  if (!lines.length && !next.length) return null;
  return { title, lines, next, limits: strings(data.limits), sources, waiting: raw.state === 'WAITING_ON_YOU' };
}

export function readStory(declaration: OutputDeclaration | undefined): StoryData | null {
  if (!declaration || declaration.componentKind !== 'STORY' || declaration.kindVersion !== 1) return null;
  return readStoryBody(declaration, titleOf(declaration, ''));
}

// Outputs no panel could draw: an unknown kind or an unsupported version. Each is shown as its own plain fallback words.
export function undrawnFallbacks(
  outputs: readonly OutputDeclaration[],
  drawn: (declaration: OutputDeclaration) => boolean
): { declaration: OutputDeclaration; lines: string[] }[] {
  return outputs.flatMap((declaration) => {
    if (declaration.componentKind === 'PUZZLE' || drawn(declaration)) return [];
    const lines = (declaration.fallback ?? []).flatMap((block) => (block.data?.text ? [block.data.text] : []));
    return lines.length ? [{ declaration, lines }] : [];
  });
}
