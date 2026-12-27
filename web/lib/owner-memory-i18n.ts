// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6: the owner's controls over what is remembered)
// Constitutional basis: C-042 (Vocabulary Mandate), C-059, C-063
// Every word of the owner-memory page is a key here; a regional language is a new catalogue added to `catalogues`.

import type { SupportedLocale } from './preferences';

const en = {
  title: 'What your agent remembers from you',
  intro:
    'These are things you told your agent. You can correct one or ask your agent to forget it. Forgotten items are not used again, and nothing automatic brings them back; only something you say later can.',
  empty: 'Nothing is remembered from you yet.',
  loading: 'Loading…',
  unavailable: 'This is not available right now.',
  saidOn: 'You said this on',
  correct: 'Correct',
  forget: 'Forget',
  save: 'Save correction',
  cancel: 'Cancel',
  correctionLabel: 'What it should say',
  forgotten: 'Forgotten. Not used any more.',
  earlierHeading: 'What you said before',
  correctedNote: 'Corrected by you',
  restatedNote: 'You said this again after asking to forget it',
  refused: 'That could not be saved. Use plain words, 6 to 200 characters, without phone numbers or email addresses.',
  retractedRefused: 'This was forgotten, so it cannot be corrected. Tell your agent again if it still matters.',
  failed: 'That did not work. Nothing was changed.',
  kinds: {
    CONSTRAINT: 'Something to avoid',
    PREFERENCE: 'A preference',
    CORRECTION: 'A correction',
    STATEMENT: 'Something you said',
  } as Record<string, string>,
};

export type OwnerMemoryMessages = typeof en;

const catalogues: Partial<Record<SupportedLocale, OwnerMemoryMessages>> = { en };

export function ownerMemoryMessages(locale: SupportedLocale): OwnerMemoryMessages {
  return catalogues[locale] ?? en;
}
