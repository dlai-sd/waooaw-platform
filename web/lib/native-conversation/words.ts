// Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.6 (WC220-R024)
// Constitutional basis: C-001, C-059, C-101

import type { NativeCopy } from './copy';
import { type KnowingStep, type WordKey, knowingStep, likelihoodKey } from './trial-outputs';

// The closed likelihood words are drawn from the reader's language; any other word the declaration carries is shown as the
// declaration wrote it. A number is never a likelihood (R024).
const WORD_COPY: Record<WordKey, keyof NativeCopy> = {
  notSure: 'wordNotSure',
  possible: 'wordPossible',
  fairlySure: 'wordFairlySure',
  verySure: 'wordVerySure',
  stretch: 'wordStretch',
  notRealistic: 'wordNotRealistic',
  takingShape: 'wordTakingShape',
};

export function likelihoodWord(copy: NativeCopy, raw: string): string {
  const key = likelihoodKey(raw);
  return key ? copy[WORD_COPY[key]] : raw;
}

const KNOWING_COPY: Record<KnowingStep, keyof NativeCopy> = {
  0: 'meterKnowing0',
  1: 'meterKnowing1',
  2: 'meterKnowing2',
  3: 'meterKnowing3',
};

export function knowingMeter(copy: NativeCopy, raw: string, given: string): { step: KnowingStep | null; word: string } {
  const step = knowingStep(raw);
  return { step, word: step === null ? given || raw : copy[KNOWING_COPY[step]] };
}
