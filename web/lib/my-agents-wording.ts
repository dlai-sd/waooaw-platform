// Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R005 plain customer wording on My Agents

export type SetupState = 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETE' | 'BLOCKED';

export function versionLabel(version: string | undefined): string | undefined {
  return version ? `Version ${version}` : undefined;
}

export function setupLabel(state: SetupState, enabledSkillCount: number): string {
  return state === 'COMPLETE' && enabledSkillCount === 0
    ? 'Setup complete, no skills enabled yet'
    : state.replaceAll('_', ' ');
}

export function setupNextStep(state: SetupState, hasGoal: boolean): string | undefined {
  if (state === 'COMPLETE') return undefined;
  if (state === 'BLOCKED') return 'Setup is waiting on you. Open the conversation to see what is needed.';
  return hasGoal
    ? 'Keep going in the conversation to finish setting up.'
    : 'Open the conversation and tell your agent your first goal.';
}

export type CommercialState = 'PAUSED' | 'ENDING';

const dayWords = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

/** Billing, not the relationship, knows a Hire is paused or ending; the date is billing's own. */
export function commercialStatus(
  state: CommercialState | undefined,
  until: Date | string | undefined
): string | undefined {
  if (!state) return undefined;
  const date = until ? new Date(until) : undefined;
  const when = date && !Number.isNaN(date.getTime()) ? dayWords.format(date) : 'a date billing will confirm';
  return state === 'PAUSED' ? `Paused until ${when}` : `Ending on ${when}`;
}

const endDay = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'Asia/Kolkata',
});

/** WC197-R005: the end date the platform recorded, with the days left counted from it; never a date made up on the page. */
export function endDateLabel(endsAt: Date | string, kind: string | undefined, now: Date): string {
  const end = new Date(endsAt);
  const lead = kind === 'TRIAL' ? 'Trial' : 'Hire';
  if (Number.isNaN(end.getTime())) return `${lead} end date to be confirmed`;
  const days = Math.ceil((end.getTime() - now.getTime()) / 86_400_000);
  const date = endDay.format(end);
  if (days < 0 || end.getTime() <= now.getTime()) return `${lead} ended ${date}`;
  return `${lead} ends ${date} · ${days} day${days === 1 ? '' : 's'} left`;
}
