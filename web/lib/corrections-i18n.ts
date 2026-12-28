// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (the owner's view of corrected figures)
// Constitutional basis: C-042 (Vocabulary Mandate), C-059, C-063
// Every word of the corrections page is a key here; a regional language is a new catalogue added to `catalogues`.

import type { SupportedLocale } from './preferences';

const en = {
  title: 'Corrections to figures you were shown',
  intro:
    'Sometimes a figure your agent showed you turns out to be wrong. When that happens it is corrected here, with the reason. Nothing is hidden.',
  empty: 'No figure you were shown has been corrected.',
  loading: 'Loading…',
  unavailable: 'This is not available right now.',
  was: 'Shown before',
  now: 'Correct figure',
  reason: 'Why it changed',
  told: 'You were told about this correction.',
  notTold: 'You have not been told about this correction until now.',
};

export type CorrectionsMessages = typeof en;

const catalogues: Partial<Record<SupportedLocale, CorrectionsMessages>> = { en };

export function correctionsMessages(locale: SupportedLocale): CorrectionsMessages {
  return catalogues[locale] ?? en;
}
