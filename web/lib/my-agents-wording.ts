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
