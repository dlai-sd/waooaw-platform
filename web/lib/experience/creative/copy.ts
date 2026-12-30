// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09, S10, S15 (English only; others fall back and say so)
// Constitutional basis: C-059, C-063

import type { DecisionStage, ExecutionClaim } from './model';

const english = {
  title: 'Campaign and creative work',
  loading: 'Loading the campaign…',
  failed: 'The campaign could not be loaded.',
  retry: 'Try again',
  briefTitle: 'Campaign direction',
  notSet: 'Not set in the brief',
  theme: 'Theme',
  palette: 'Palette',
  narrative: 'Narrative',
  tone: 'Tone',
  objective: 'Objective',
  noBrief: 'There is no campaign brief yet.',
  viewMonth: 'Month',
  viewWeek: 'Week',
  viewPlatforms: 'Platforms',
  viewStoryboard: 'Storyboard',
  calendarTitle: 'Calendar',
  calendarEmpty: 'Nothing is on the calendar for this view.',
  undated: 'No date',
  noPlatform: 'No platform named',
  slot: 'Scheduled slot',
  tentative: 'Tentative: a suggested date, not a booked slot',
  notContent: 'Not a post',
  planOnlyChip: 'Plan only',
  select: 'Open',
  artifactTitle: 'Review this item',
  noArtifact: 'No locked version exists for this item yet, so there is nothing to approve.',
  version: 'Version',
  currentVersion: 'Current version',
  priorVersion: 'Earlier version',
  digest: 'Digest',
  caption: 'Caption and copy',
  noCaption: 'No caption text is recorded for this version.',
  hashtags: 'Hashtags',
  channel: 'Channel',
  format: 'Format',
  limitations: 'Limitations',
  noLimitations: 'No limitations are recorded.',
  checks: 'Review checks',
  noChecks: 'No review checks are recorded for this version.',
  checkPassed: 'Passed',
  checkFailed: 'Not passed',
  mediaTitle: 'Media',
  briefOnly: 'Brief only: no picture or video exists yet. This is the description of what is planned.',
  noImageBrief: 'No description of the picture is recorded.',
  previewUnavailable: 'Preview unavailable: the picture cannot be shown to you here yet.',
  motionUnavailable: 'No video or audio exists to play. Only the plan for it is recorded.',
  assetReference: 'Asset reference',
  aiMade: 'Made with AI',
  notAiMade: 'Not marked as made with AI',
  provenance: 'Where the facts came from',
  compareTitle: 'Compare versions',
  noDifferences: 'These two versions have no differences in the recorded fields.',
  before: 'Before',
  after: 'After',
  staleApproval: 'The approval given to an earlier version does not apply to this one. It needs its own approval.',
  feedbackTitle: 'Ask for a change',
  feedbackLabel: 'What should change?',
  feedbackHint: 'This asks for a new version. It does not approve anything and does not publish.',
  feedbackSend: 'Ask for a new version',
  feedbackEmpty: 'Write what should change first.',
  feedbackTooLong: 'That is too long. Shorten it.',
  feedbackSuperseded: 'This version has been replaced. Ask about the current version.',
  feedbackSent: 'Your request is recorded and waiting for a new version.',
  feedbackPending: 'A new version was requested and is not here yet. The version shown is still the old one.',
  feedbackStale: 'The page is out of date. Refresh, then ask again.',
  feedbackStopped: 'Work is stopped, so a change cannot be requested now.',
  feedbackFailed: 'The request could not be sent. Try again.',
  decisionTitle: 'Your decisions',
  stepApprove: 'Step 1: approve this exact version',
  stepScope: 'Step 2: confirm exactly what may be done',
  approveAction: 'Approve this version',
  scopeAction: 'Confirm what may be done',
  done: 'Done',
  waiting: 'Waiting for you',
  exactScope: 'Exact scope',
  scopeItem: 'This item',
  scopeDigest: 'This version only',
  scopeChannel: 'Channel',
  scopeAccount: 'Account',
  scopeTiming: 'Timing',
  scopeNotRecorded: 'The scope you confirmed has no channel or timing recorded, so none is shown.',
  scopeBeforeConfirm:
    'Confirming covers only this item and this exact version, on the channel and in the time the record states.',
  consequences: 'What happens next',
  expiryNotShown:
    'The expiry window is not shown to you here. An expired approval or confirmation is refused and must be given again.',
  decidedAt: 'Decided',
  approvalExpired: 'The approval has expired. Approve this version again.',
  scopeExpired: 'The confirmation has expired. It was refused. Confirm again after a current approval.',
  scopeStale: 'The confirmation is out of date because your rules changed. Confirm again.',
  superseded: 'This version was replaced by a newer one. Its decisions no longer apply.',
  notReviewable: 'This version cannot be decided on now.',
  readyNote: 'Both decisions are recorded for this version. That is permission, not a result.',
  approvalNotPublish: 'Approving does not publish. Confirming what may be done is a separate step.',
  decisionFailed: 'The decision was not recorded.',
  strongSignIn: 'This needs a fresh secure sign in.',
  decisionRecorded: 'Recorded.',
  executionTitle: 'What has happened',
  claimPlanOnly: 'Plan only. Nothing is scheduled or sent for this item.',
  claimNotAuthorised: 'Nothing has been done. It still needs your two decisions.',
  claimExecutor: 'No way to carry this out is available yet, so nothing is scheduled or sent.',
  claimPending: 'Waiting, not done',
  claimFailed: 'It did not complete',
  claimHalted: 'It was stopped before it finished',
  receiptTitle: 'Receipt',
  receiptDigest: 'Bound to version digest',
  receiptEvidence: 'Evidence',
  receiptProvider: 'Provider reference',
  receiptAt: 'Recorded',
  stages: {
    SUPERSEDED: 'Replaced',
    NOT_REVIEWABLE: 'Not open for decision',
    NEEDS_APPROVAL: 'Needs approval',
    APPROVAL_EXPIRED: 'Approval expired',
    NEEDS_SCOPE: 'Needs confirmation',
    SCOPE_EXPIRED: 'Confirmation expired',
    SCOPE_STALE: 'Confirmation out of date',
    READY: 'Both decisions recorded',
  } as Record<DecisionStage, string>,
  pendingStates: {
    PROPOSED: 'Proposed',
    APPROVED: 'Approved, not started',
    EXECUTING: 'In progress',
    QUEUED: 'Queued',
  } as Record<string, string>,
} as const;

export type CreativeCopy = {
  [Key in keyof typeof english]: (typeof english)[Key] extends string ? string : (typeof english)[Key];
};

export function creativeCopy(locale: string): { copy: CreativeCopy; translated: boolean } {
  return { copy: english, translated: locale === 'en' };
}

export const claimLine = (copy: CreativeCopy, claim: ExecutionClaim): string | null => {
  switch (claim.kind) {
    case 'PLAN_ONLY':
      return copy.claimPlanOnly;
    case 'NOT_AUTHORISED':
      return copy.claimNotAuthorised;
    case 'EXECUTOR_UNAVAILABLE':
      return copy.claimExecutor;
    case 'PENDING':
      return `${copy.claimPending}: ${copy.pendingStates[claim.state] ?? claim.state.toLowerCase()}`;
    case 'FAILED':
      return copy.claimFailed;
    case 'HALTED':
      return copy.claimHalted;
    case 'DONE':
      return null;
  }
};
