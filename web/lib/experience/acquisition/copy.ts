// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S03, S08 (ADD-01, ADD-04..08, M03-A02..A08, D05, P02-A04, P02-A05)
// Constitutional basis: C-059, C-063

import type { SupportedLocale } from '@/lib/preferences';

// The words of free profiling and of the profile and package-fit presentation. Fit words, reasons, ranges and prices arrive from
// the server and are shown as they come; this file holds only the frame around them. It promises no outcome, no price and no
// capacity. Free profiling and trial wording never says employment: only a confirmed hire does (ADD-01). The shared-team voice is
// kept ("I" for the professional, "we / our" for the pair). Only English is authored; other locales fall back and say so.
const english = {
  // S03: discovery and free profiling entry.
  freeTitle: 'Free profiling for our business',
  freeLead: 'I will learn about our business, piece by piece, and show you what I find.',
  freeNoPayment: 'Free profiling needs no payment and no card.',
  freeHireAnyTime: 'You can hire me before, during or after profiling. It is the same profiling whenever you choose.',
  freeStart: 'Start free profiling',
  freeStarting: 'Starting our free profiling…',
  freeReadFinished: 'Read our finished profile',
  freeQueuedTitle: 'Our free profiling is waiting for room',
  freeQueuedPosition: 'You are number {n} in line.',
  freeQueuedFallback: 'Your free profiling is waiting for room. Nothing was started or charged.',
  freeClosedTitle: 'Free profiling is not open right now',
  freeClosedFallback: 'Free profiling is not open right now. Nothing was started or charged.',
  freeSignedOut: 'Please sign in so I can keep our profile safe for you.',
  freeRegister: 'Please finish registering first, then we can begin.',
  freeFailed: 'Free profiling could not start just now. Nothing was charged. Please try again in a few minutes.',

  // S08: the profile, on its own.
  profileTitle: 'Our business profile',
  profileStandsAlone: 'This profile stands on its own. A package suggestion is optional and comes after it.',
  profileNotThere: 'Our profile is not here yet. I will show it as soon as I have drawn it.',
  profileWaiting: 'I am waiting for what I need before I score us once, fairly.',
  completenessLabel: 'How complete our picture is',
  completenessLine: '{done} of {total} pieces are in place',
  completenessNote:
    'This is completeness only. It says how much I know, not how mature our marketing is, and not which package fits.',
  maturityLabel: 'Where our marketing stands',
  maturityRange: 'Between {low} and {high} on a scale of {of}',
  maturityUnknown: 'I cannot say yet. I need more evidence first, and I will not guess a score.',
  dimensionUncertain: 'Not clear yet: I need more evidence',
  dimensionRange: '{low} to {high} of {of}',
  dimensionEvidence: 'What I read',
  dimensionPoint: 'Talk about this',
  dimensionsLabel: 'What I looked at',
  limitsTitle: 'What I cannot see yet',
  limitsQuestion: 'The one thing that would help most: {question}',
  goalsTitle: 'Goals we declared',
  goalsNone: 'No goals are declared in our profile yet.',
  opportunitiesTitle: 'Opportunities',
  opportunitiesNone: 'The profile does not name an opportunity yet. I will not invent any.',
  opportunitiesLifts: 'What the profile says would lift it',

  // S08: the priorities the current package can cover (the plan's own counted levels).
  prioritiesTitle: 'What our current package can cover',
  prioritiesLine: '· {level}',
  prioritiesActing: 'I can work on this with our package',
  prioritiesWatching: 'I can watch this and advise, not act, with our package',
  prioritiesOff: 'Not covered by our package right now',
  prioritiesNote:
    'These levels come from our plan and package. I do not rank them or promise a result. Choose one to talk about it.',

  // S08: package fit (server words only).
  fitTitle: 'Which package could suit us',
  fitChecking: 'Looking at our package…',
  fitUnavailable: 'I cannot read our package fit right now. I am not saying it fits.',
  fitUnknown: 'I cannot say which package fits us yet, and I will not claim one.',
  fitAskEvidence: 'Tell me a little more about our business and I will say.',
  fitAskButton: 'Tell me more',
  fitPick: 'For us I would suggest {name}.',
  fitValidated: 'The package you hired fits what I see: {name}.',
  fitHiredOwn: 'About the package you hired, {name}:',
  fitUpgrade:
    'Looking at what we want to do, {name} is the closest fit. Here is why. You decide, and nothing changes unless you choose.',
  fitNotAssessed: 'I cannot confirm your current plan against what I see right now, so I will not say whether it fits.',
  fitWhy: 'Why',
  fitCoverage: 'What it covers',
  fitPrice: 'Current price: {price} including GST, from our price list.',
  fitHiredAsQuoted:
    'Billing has not started yet, so this is the package you were quoted. Once billing starts I will use your current plan.',
  fitFromTrial: 'This comes from our free profiling.',
  fitOptions: 'See package options and billing',
  fitCapacity: 'What we have left this period',
  fitCapacityLine: '{label}: {remaining} of {quantity} left',
  fitNoPromise: 'This is a suggestion from what I can see, not a promise of results.',
} as const;

export type AcquisitionCopy = { [Key in keyof typeof english]: string };

export function acquisitionCopy(locale: SupportedLocale | string): { copy: AcquisitionCopy; translated: boolean } {
  return { copy: english, translated: locale === 'en' };
}
