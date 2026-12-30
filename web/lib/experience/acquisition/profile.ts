// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S08 (M03-A02, M03-A03, M03-A04, P02-A04, R02-01, ADD-04, ADD-05, ADD-08); EA-1 §4
// Constitutional basis: C-001, C-059, C-063, C-101

import type { ProfileData } from '@/lib/native-conversation/panels';
import type { OutputDeclaration, PuzzleData } from '@/lib/puzzle/declaration';

// The profile as the server declared it. Three things are kept apart on purpose (ADD-04): COMPLETENESS (how much of the picture
// is in place), MATURITY (the profile's own rating range) and FIT (a package suggestion, in fit.ts). This file computes none of
// them: completeness is the declaration's progress, maturity is its level range, and neither is derived from counts of facts or
// mentions. The legacy keyword score in web/lib/workbench/maturity.ts is not read here (ADD-08).

export type Completeness = { done: number; total: number };
export type Maturity =
  | { kind: 'RANGE'; low: number; high: number; of: number; word: string; confidence: string }
  | { kind: 'UNKNOWN' };
export type DimensionView = {
  dimId: string;
  name: string;
  // A dimension the profiler has not rated is uncertain, never a low score.
  rated: boolean;
  low: number;
  high: number;
  word: string;
  evidence: string[];
};
export type ProfileView = {
  // ABSENT (no declaration), WAITING (the server says it lacks what it needs), READY.
  state: 'ABSENT' | 'WAITING' | 'READY';
  completeness: Completeness | null;
  maturity: Maturity;
  dimensions: DimensionView[];
  limits: string[];
  // What the profile itself declares as the place to improve (its biggest leak) and the lifts it names for that dimension.
  opportunities: { leak: string; lifts: { signalId: string; signal: string; text: string }[] };
  question: string;
  intro: string;
};

const noOpportunities: ProfileView['opportunities'] = { leak: '', lifts: [] };

export function profileView(profile: ProfileData | null, puzzle: PuzzleData | null): ProfileView {
  const completeness = puzzle ? { done: puzzle.progress.inPlace, total: puzzle.progress.total } : null;
  if (!profile)
    return {
      state: 'ABSENT',
      completeness,
      maturity: { kind: 'UNKNOWN' },
      dimensions: [],
      limits: [],
      opportunities: noOpportunities,
      question: '',
      intro: '',
    };
  const waiting = profile.state === 'NOT_READY' || profile.state === 'READY_TO_RUN';
  const level = profile.level;
  const leakDimension = profile.dimensions.find((dimension) => dimension.leak);
  return {
    state: waiting ? 'WAITING' : 'READY',
    completeness,
    maturity:
      !waiting && level
        ? {
            kind: 'RANGE',
            low: level.low,
            high: level.high,
            of: level.of,
            word: level.word,
            confidence: level.confidence,
          }
        : { kind: 'UNKNOWN' },
    dimensions: waiting
      ? []
      : profile.dimensions.map((dimension) => ({
          dimId: dimension.dimId,
          name: dimension.name,
          rated: dimension.rated,
          low: dimension.low,
          high: dimension.high,
          word: dimension.word,
          evidence: dimension.signals.map((signal) => signal.evidence).filter(Boolean),
        })),
    limits: profile.limits,
    opportunities: waiting
      ? noOpportunities
      : {
          leak: profile.leakText,
          lifts: (leakDimension?.signals ?? []).flatMap((signal) =>
            signal.upside ? [{ signalId: signal.signalId, signal: signal.name, text: signal.upside }] : []
          ),
        },
    question: profile.question,
    intro: profile.intro,
  };
}

// Choosing a dimension binds the exact subject: the dimension's id at the version of the declaration that showed it. Context
// only, as for a tile; it never sets a skill.
export const profileSubject = (declaration: OutputDeclaration, dimId: string) => ({
  subjectId: dimId,
  subjectVersion: declaration.outputId,
});
