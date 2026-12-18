// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R060)
// Constitutional basis: C-001, C-059, C-101

import type { OutputDeclaration } from '@/lib/puzzle/declaration';

// The goals view and the business profile are declarations too: this file only reads them, and says nothing when a
// declaration is absent, so the panels can show an honest waiting state. No figure or name is written here (R047, R064).

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown, fallback = ''): string => (typeof value === 'string' ? value : fallback);
const num = (value: unknown, fallback = 0): number => (typeof value === 'number' && Number.isFinite(value) ? value : fallback);
const list = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);

export type GoalCard = {
  goalId: string;
  text: string;
  by: string;
  now: string;
  likelihood: string;
  needs: string;
  confirmed: boolean;
};
export type GoalsData = { goals: GoalCard[]; examples: string[] };

export function readGoals(declaration: OutputDeclaration | undefined): GoalsData | null {
  if (!declaration || !Array.isArray(declaration.data.goals)) return null;
  const goals = declaration.data.goals.flatMap((raw): GoalCard[] =>
    isRecord(raw) && typeof raw.goalId === 'string'
      ? [
          {
            goalId: raw.goalId,
            text: text(raw.text, raw.goalId),
            by: text(raw.by),
            now: text(raw.now),
            likelihood: text(raw.likelihood),
            needs: text(raw.needs),
            confirmed: raw.state === 'CONFIRMED',
          },
        ]
      : []
  );
  return { goals, examples: list(declaration.data.examples).filter((item): item is string => typeof item === 'string') };
}

export type Signal = {
  signalId: string;
  name: string;
  rating: number;
  inside: boolean;
  locked: boolean;
  evidence: string;
  source: string;
  upside: string;
  why: string;
  estimate: string;
};
export type Dimension = {
  dimId: string;
  name: string;
  tool: string;
  low: number;
  high: number;
  word: string;
  hueIndex: number;
  leak: boolean;
  signals: Signal[];
};
export type PackageFit = {
  packageCode: string;
  displayName: string;
  priceInclGstPaise: number | null;
  fitWord: string;
  pick: boolean;
  why: string[];
};
export type ProfileData = {
  level: { low: number; high: number; of: number; word: string } | null;
  dimensions: Dimension[];
  summary: string;
  packages: PackageFit[];
};

export function readProfile(declaration: OutputDeclaration | undefined): ProfileData | null {
  if (!declaration || !Array.isArray(declaration.data.dimensions)) return null;
  const data = declaration.data;
  const dimensions = list(data.dimensions).flatMap((raw, index): Dimension[] => {
    if (!isRecord(raw) || typeof raw.dimId !== 'string') return [];
    const signals = list(raw.signals).flatMap((item): Signal[] =>
      isRecord(item) && typeof item.signalId === 'string'
        ? [
            {
              signalId: item.signalId,
              name: text(item.name, item.signalId),
              rating: Math.min(5, Math.max(0, num(item.rating))),
              inside: item.mode === 'IN',
              locked: item.locked === true,
              evidence: text(item.evidence),
              source: text(item.source),
              upside: text(item.upside),
              why: text(item.why),
              estimate: text(item.estimate),
            },
          ]
        : []
    );
    const rating = isRecord(raw.rating) ? raw.rating : {};
    return [
      {
        dimId: raw.dimId,
        name: text(raw.name, raw.dimId),
        tool: text(raw.tool),
        low: num(rating.low),
        high: num(rating.high, num(rating.low)),
        word: text(raw.word),
        hueIndex: Math.min(7, Math.max(1, Math.floor(num(raw.hueIndex)) || (index % 7) + 1)),
        leak: raw.leak === true,
        signals,
      },
    ];
  });
  const level = isRecord(data.level)
    ? { low: num(data.level.low), high: num(data.level.high, num(data.level.low)), of: num(data.level.of, 5), word: text(data.level.word) }
    : null;
  const recommendation = isRecord(data.recommendation) ? data.recommendation : {};
  const packages = list(recommendation.packages).flatMap((raw): PackageFit[] =>
    isRecord(raw) && typeof raw.packageCode === 'string'
      ? [
          {
            packageCode: raw.packageCode,
            displayName: text(raw.displayName, raw.packageCode),
            priceInclGstPaise: typeof raw.priceInclGstPaise === 'number' ? raw.priceInclGstPaise : null,
            fitWord: text(raw.fitWord),
            pick: raw.pick === true,
            why: list(raw.why).filter((item): item is string => typeof item === 'string'),
          },
        ]
      : []
  );
  return { level, dimensions, summary: text(recommendation.summary), packages };
}

// The first declared output that carries the named field; the field, not a component name, says what it is (R047).
export function findCarrying(outputs: readonly OutputDeclaration[], field: string): OutputDeclaration | undefined {
  return outputs.find((output) => Array.isArray(output.data[field]));
}

export function plainFallback(declaration: OutputDeclaration | undefined): string[] {
  return (declaration?.fallback ?? []).flatMap((block) => (block.data?.text ? [block.data.text] : []));
}
