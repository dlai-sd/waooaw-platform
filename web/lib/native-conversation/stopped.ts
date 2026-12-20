// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R064)
// Constitutional basis: C-001, C-049, C-059, C-101

import type { NativeCopy } from './copy';

// A customer never reads an internal code. Each state or reason the platform names in capitals becomes plain words here, in one
// place, and anything it does not know is left out rather than printed.

const STOPPED = new Set(['STOPPED_EMERGENCY', 'EMERGENCY_STOPPED', 'STOPPED']);

// The relationship (or the availability of the professional) is stopped by Emergency Stop.
export const isStopped = (state: string | null | undefined): boolean => STOPPED.has((state ?? '').toUpperCase());

const WORDS: Record<string, keyof NativeCopy> = {
  DISCOVERED: 'wordDiscovered',
  INTERVIEWING: 'wordInterviewing',
  TRIAL_ACTIVE: 'wordTrialActive',
  TRIAL: 'wordTrialActive',
  CONFIGURING: 'wordConfiguring',
  CONTRACT_PENDING_ACCEPTANCE: 'wordContractPending',
  CONTRACT_ACCEPTED_PENDING_PAYMENT: 'wordPaymentPending',
  ACTIVATION_PENDING: 'wordActivationPending',
  PENDING: 'wordActivationPending',
  ACTIVE: 'wordActive',
  PAUSED: 'wordPaused',
  STOPPED_EMERGENCY: 'stoppedBadge',
  EMERGENCY_STOPPED: 'stoppedBadge',
  STOPPED: 'stoppedBadge',
  TERMINATED: 'wordTerminated',
  EXPIRED: 'wordTerminated',
  CONVERTED: 'wordConverted',
  UNRESOLVED: 'wordUnknown',
  NO_ACCEPTED_SKILL: 'wordNoSkill',
  AVAILABLE: 'wordAvailable',
  DEGRADED: 'wordDegraded',
  UNAVAILABLE: 'wordUnknown',
};

// What an internal code looks like: capitals and digits in two or more words joined by underscores.
const CODE = /\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b/g;
export const looksLikeCode = (text: string): boolean => /^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+$/.test(text.trim());

// A status shown as it came when it is one plain word; an internal code (two or more words joined by underscores, or a stop) is
// written in plain words.
export function customerWord(code: string, copy: NativeCopy): string {
  return looksLikeCode(code) || isStopped(code) ? plainCode(code, copy) : code;
}

// The plain words for one code. A code with no entry gives `fallback` when one is given (for example the professional's own display
// name), otherwise "not available right now".
export function plainCode(code: string, copy: NativeCopy, fallback?: string): string {
  const key = WORDS[code.trim().toUpperCase()];
  if (key) return copy[key] as string;
  return fallback ?? copy.wordUnknown;
}

// Free text from the platform (a blocker line, a status) with every code in it written in plain words; a code that has no plain
// words is dropped.
export function withoutCodes(text: string, copy: NativeCopy): string {
  return text
    .replace(CODE, (code) => {
      const key = WORDS[code];
      return key ? (copy[key] as string) : '';
    })
    .replace(/\s{2,}/g, ' ')
    .trim();
}
