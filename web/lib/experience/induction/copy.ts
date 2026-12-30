// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04, S07 (D06-01..04, BP05-08, R04-03, ADD-31)
// Constitutional basis: C-059, C-063

import type { SupportedLocale } from '@/lib/preferences';
import { chromeFor } from '../chrome-locales';

// The words around the induction: the welcome on hire, the carried-over understanding and the jigsaw's equivalent list and
// status lines. The shared-team voice of the native copy is kept: "I" for the professional, "we / our" for the pair. The tile
// state words are NOT here: the jigsaw already has them in every language (stateWait .. stateConfirmed). Only English is
// authored; any other locale falls back to it and says so (`translated: false`).
const english = {
  // D06: thanks the customer, shows excitement, speaks of our business, stays short.
  welcomeTitle: 'Thank you for hiring me',
  welcomeLine: 'I am excited to begin. From today I work as part of our business, and I am glad it is ours.',
  welcomeNextBefore: 'We start our profile together, from the very first piece.',
  welcomeNextDuring: 'We carry on with our profile from exactly the piece where we stopped.',
  welcomeNextAfter: 'Our profile is already done, so we go straight to our goals and our plan.',
  welcomeNextUnknown: 'We carry on from where we were, and nothing you confirmed will be asked again.',
  welcomeDismiss: 'Let us begin',
  welcomeRegion: 'A welcome to our business',

  // Trial and free-profiling wording: it never says employment.
  freeProfilingBadge: 'Free profiling',
  freeProfilingNoPayment:
    'Free profiling needs no payment and no card. Hiring me is a separate choice you can make at any time.',

  // Continuity (the carried-over understanding).
  continuityTitle: 'What came across from our free profiling',
  continuityNone: 'Nothing came across from a free profiling, so we start fresh.',
  continuityUnavailable:
    'I cannot read what came across from our free profiling right now. I am not showing it as done.',
  continuityFacts: 'Facts you confirmed, kept with where they came from',
  continuityFactsNone: 'No confirmed facts came across.',
  continuityPreviews: 'Previews we made',
  continuityLessons: 'Lessons I learned',
  continuityCount: '{n} kept',
  continuityOnlyCarried:
    'Only confirmed facts, previews and lessons came across. Nothing else was copied, and nothing from an expired or erased trial was brought back.',
  continuityLinkedOn: 'Linked on {date}',
  continuityNotAskedAgain: 'I will not ask about these again.',
  timelineTitle: 'What we did together in free profiling',
  timelineUnavailable: 'I cannot read the timeline of our free profiling right now, so I am not showing it as done.',
  factYouTold: 'You told me',
  factWorkedOut: 'I worked it out',
  factFromTrial: 'From our free profiling',
  pieceReferenced: 'Our {kind}, from our free profiling',
  pieceKindPuzzle: 'business profile pieces',
  pieceKindProfile: 'profile',
  pieceKindGoals: 'goals',
  pieceKindPlan: 'plan',
  pieceUnavailable: 'Not shown here yet. I cannot read it from this page, and I will not pretend it is done.',
  pieceNewer: 'This is the latest version from our free profiling.',
  pieceChecking: 'Reading it from our free profiling…',
  pointedAvailable: 'You were pointing at “{label}” in our {kind}. It is still here, from our free profiling.',
  pointedNewer:
    'You were pointing at “{label}” in our {kind}. A newer version has been made since, so please point again if you meant the new one.',
  pointedUnavailable:
    'You were pointing at “{label}” in our {kind}. I cannot read it from this page right now, so I will not treat it as still selected.',
  pieceRefresh: 'Check again',
  pieceRefreshAsk: 'You can also ask me in the conversation to refresh it.',

  // Jigsaw: equivalent list and status (ADD-31) and the motion states with their reduced-motion equivalent (BP05-08).
  tilesLabel: 'Our profile pieces, as a list',
  tilesCategory: '{label}: {done} of {total} in place',
  tilesNeeded: 'Needed',
  tilesOptional: 'Optional',
  tilesPurpose: 'What it is for',
  tilesPurposeNeeded: 'Part of {category}, and I need it.',
  tilesPurposeOptional: 'Part of {category}. It helps, and you may leave it.',
  tilesSource: 'Read from',
  tilesValue: 'What I have',
  tilesReview: 'Please check: this is not settled yet',
  tilesSelect: 'Choose this piece',
  tilesSelected: 'Chosen: I am listening about it',
  tilesNone: 'Our profile pieces are not here yet.',
  tilesProgress: '{done} of {total} pieces are in place',
  statusAttentive: 'I am listening about {piece}.',
  statusClarifying: 'I need a little more about {piece}. It stays open until we agree.',
  statusProcessing: 'I am reading what you gave me.',
  statusEnlightenment: 'I have understood it.',
  statusGracefulFit: 'It fits into place.',
  statusCelebration: 'Well done, that part of our business is complete.',
  statusCelebrationAll: 'Well done, our whole picture is understood.',
  statusRegion: 'What is happening on our profile',
} as const;

export type InductionCopy = { [Key in keyof typeof english]: string };

export function inductionCopy(locale: SupportedLocale | string): { copy: InductionCopy; translated: boolean } {
  const chrome = chromeFor(locale);
  return { copy: chrome ? { ...english, ...chrome.tiles } : english, translated: locale === 'en' };
}
