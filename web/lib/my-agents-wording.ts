// Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R005 plain customer wording on My Agents

export type SetupState = 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETE' | 'BLOCKED';

export function versionLabel(version: string | undefined): string | undefined {
  return version ? `Version ${version}` : undefined;
}

export function setupNextStep(state: SetupState, hasGoal: boolean): string | undefined {
  if (state === 'COMPLETE') return undefined;
  if (state === 'BLOCKED') return 'Setup is waiting on you. Open the conversation to see what is needed.';
  return hasGoal
    ? 'Keep going in the conversation to finish setting up.'
    : 'Open the conversation and tell your agent your first goal.';
}
