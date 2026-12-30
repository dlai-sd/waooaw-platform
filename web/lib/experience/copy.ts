// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S15 (M07-A05, M07-A08-04 fallback explicit)
// Constitutional basis: C-059, C-063

import type { SupportedLocale } from '@/lib/preferences';
import { chromeFor } from './chrome-locales';

// Chrome copy for the experience. English is the authored source. The ten other locales get AI-written chrome translations
// (chrome-locales.ts; retry reuses the existing i18n `tryAgain`); anything narrative stays English and says so
// (`translated: false`) instead of passing English off as translated.
const english = {
  skipToConversation: 'Skip to conversation',
  skipToOutcome: 'Skip to outcome',
  skipToRights: 'Skip to your rights',
  conversationRegion: 'Conversation',
  outcomeRegion: 'Outcome',
  showOutcome: 'Show outcome',
  backToConversation: 'Back to conversation',
  collapseOutcome: 'Collapse outcome',
  expandOutcome: 'Expand outcome',
  resizeConversation: 'Resize conversation',
  rightsRegion: 'Your rights',
  rightsIntro: 'These work without the assistant.',
  rightStop: 'Stop work',
  rightDelegatedAutonomy: 'Working on its own: pause or revoke',
  rightBilling: 'Billing and termination',
  rightDataRequests: 'Data requests',
  rightEvidenceExport: 'Export evidence',
  rightLearning: 'What it learned: export or erase a lesson',
  availabilityAvailable: 'Available',
  availabilityUnknown: 'Not confirmed yet',
  availabilityFlagOff: 'Switched off',
  availabilityNoRoute: 'Not offered yet',
  availabilityStopped: 'Stopped',
  availabilityForbidden: 'Not permitted for you',
  availabilityStale: 'Out of date, refresh',
  statusLabel: 'Status',
  stoppedNotice: 'Work is stopped. Your rights below still work.',
  deniedNotice: 'You do not have access to this relationship. Your rights below still work.',
  inferenceUnavailableNotice: 'The assistant is unavailable. Your rights below still work.',
  emptyOutcome: 'Nothing to show yet.',
  loadingOutcome: 'Loading the outcome…',
  retry: 'Try again',
  localeFallbackNotice: 'This page is shown in English. A translation is not available yet.',
  unavailableOutput: 'This item cannot be shown here yet.',
  unavailableOutputKind: 'Kind',
  openRelationship: 'Back to your professional',
} as const;

export type ExperienceCopy = { [Key in keyof typeof english]: string };

export function experienceCopy(locale: SupportedLocale | string): { copy: ExperienceCopy; translated: boolean } {
  const chrome = chromeFor(locale);
  // translated stays false for a locale whose narrative is English: the chrome is localised, the fallback notice still shows.
  return { copy: chrome ? { ...english, ...chrome.shell, retry: chrome.retry } : english, translated: locale === 'en' };
}
