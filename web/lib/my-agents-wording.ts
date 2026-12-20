// Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R005 plain customer wording on My Agents
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-059, C-063, C-101

import { type PageCopy, fillPage, pageCopy } from './page-i18n';

const english = pageCopy('en');

export type SetupState = 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETE' | 'BLOCKED';

export function versionLabel(version: string | undefined, copy: PageCopy = english): string | undefined {
  return version ? fillPage(copy.wordingVersion, { version }) : undefined;
}

export function setupLabel(state: SetupState, enabledSkillCount: number, copy: PageCopy = english): string {
  return state === 'COMPLETE' && enabledSkillCount === 0
    ? copy.wordingSetupCompleteNoSkills
    : (copy.codes[state] ?? state.replaceAll('_', ' '));
}

export function setupNextStep(state: SetupState, hasGoal: boolean, copy: PageCopy = english): string | undefined {
  if (state === 'COMPLETE') return undefined;
  if (state === 'BLOCKED') return copy.wordingSetupBlocked;
  return hasGoal ? copy.wordingSetupKeepGoing : copy.wordingSetupFirstGoal;
}

export type CommercialState = 'PAUSED' | 'ENDING';

const dayWords = (locale: string) =>
  new Intl.DateTimeFormat(locale, { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

/** Billing, not the relationship, knows a Hire is paused or ending; the date is billing's own. */
export function commercialStatus(
  state: CommercialState | undefined,
  until: Date | string | undefined,
  copy: PageCopy = english
): string | undefined {
  if (!state) return undefined;
  const date = until ? new Date(until) : undefined;
  const when =
    date && !Number.isNaN(date.getTime()) ? dayWords(copy.dateLocale).format(date) : copy.wordingDateToConfirm;
  return fillPage(state === 'PAUSED' ? copy.wordingPausedUntil : copy.wordingEndingOn, { when });
}

const endDay = (locale: string) =>
  new Intl.DateTimeFormat(locale, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  });

/** WC197-R005: the end date the platform recorded, with the days left counted from it; never a date made up on the page. */
export function endDateLabel(
  endsAt: Date | string,
  kind: string | undefined,
  now: Date,
  copy: PageCopy = english
): string {
  const end = new Date(endsAt);
  const lead = kind === 'TRIAL' ? copy.wordingTrial : copy.wordingHire;
  if (Number.isNaN(end.getTime())) return fillPage(copy.wordingEndUnknown, { lead });
  const days = Math.ceil((end.getTime() - now.getTime()) / 86_400_000);
  const date = endDay(copy.dateLocale).format(end);
  if (days < 0 || end.getTime() <= now.getTime()) return fillPage(copy.wordingEnded, { lead, date });
  return fillPage(copy.wordingEnds, {
    lead,
    date,
    days,
    dayWord: days === 1 ? copy.wordingDay : copy.wordingDays,
  });
}
