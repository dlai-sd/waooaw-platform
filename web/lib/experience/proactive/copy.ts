// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S11 (ADD-18, M05-A05)
// Constitutional basis: C-059, C-063

// English only; other locales fall back and say so through experienceCopy().translated (WP1 gap).
export const proactiveCopy = {
  region: 'What your professional found',
  intro: 'Only meaningful findings with evidence appear here. When there is nothing meaningful, nothing is shown.',
  unavailableTitle: 'Findings from standing work are not available here yet',
  unavailableBody:
    'The path that carries a finding from the professional to you has not been confirmed in this environment, so none is shown and none is implied.',
  empty: 'Nothing needs your attention.',
  fenceNotice:
    'Work is stopped or its standing authority is paused or revoked. Pending items below are held and cannot be decided.',
  held: 'Held: no longer allowed to proceed',
  evidence: 'Evidence',
  subject: 'Subject',
  logsTitle: 'Activity record',
  stateLabel: 'Stage',
  PROPOSED: 'Proposed: not done',
  AUTHORISED: 'Authorised: approved, not yet done',
  EXECUTED: 'Executed: done, result not measured',
  MEASURED: 'Measured: result recorded',
  HALTED: 'Stopped before it was completed',
  noPush: 'You are not notified of these automatically yet; they appear here when you open this page.',
  alertsChecked:
    'When your professional proposes a finding, you are told once in your alerts. Each finding below says whether that alert exists.',
  alerted: 'Told to you in your alerts',
  alertRead: 'read',
  alertUnread: 'not yet read',
  notAlerted: 'No alert was recorded for this finding (it may be muted, or not yet raised)',
  originNotProjectedBody:
    'Work your professional started on its own cannot be told apart from other work here yet, so none is listed and none is implied.',
  DECISION: 'Needs your decision',
  OUTCOME: 'Outcome',
  LOG: 'Record',
} as const;
export type ProactiveCopy = { [Key in keyof typeof proactiveCopy]: string };
