// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05, S06 (D12-05, COMP-10, COMP-14, COMP-15, ADD-37)
// Constitutional basis: C-049, C-059, C-063

import { chromeFor } from '../chrome-locales';

// The words of the composer. Professional, direct and never casual (D12-05). Asking, directing and collaborating are all
// invited in the placeholder. English is the source; see composerCopyFor for the localised essentials.
export const composerCopy = {
  region: 'Message DiMaP',
  label: 'Your message to DiMaP',
  placeholder: 'Ask DiMaP a question, give a direction, or work something out together…',
  hint: 'Enter sends. Shift+Enter starts a new line.',
  send: 'Send message',
  sending: 'Sending',
  attach: 'Attach a file',
  attachNone:
    'Files cannot be added to this conversation yet. Describe what you need in words and DiMaP will work from that.',
  attachUnsupported:
    'This file type is not accepted here, so nothing was added. Describe it in words, or choose another file.',
  attachChecking: 'Checking the file…',
  attachAdded: 'File added.',
  attachQuarantineFailed: 'The file did not pass the safety check, so it was not added to the conversation.',
  attachFailed: 'The file could not be added, so nothing was attached. Try again.',
  mic: 'Speak your message',
  micUnavailable: 'Voice is not available in this language. You can type your message.',
  micNotAdmitted: 'Voice is not available for this relationship yet. You can type your message.',
  draftKept: 'Your message is kept. Nothing was lost.',
  clarify: 'Please tell me a little more about what you would like me to work on, then send it again.',
  stoppedNotice: 'Work is stopped. Your message is kept and can be sent when work resumes.',
  notAccessible: 'You do not have access to this relationship. Your message is kept.',
  signedOut: 'Your secure session has ended. Sign in again; your message is kept.',
  invalid: 'This message could not be accepted as written. Please adjust it and send again.',
  conflict: 'This message was already used for a different request. Edit it slightly and send again.',
  contextRefresh: 'The latest details could not be confirmed. Your message is kept; try again.',
  unavailable: 'The message could not be delivered. Your message is kept.',
  retry: 'Send again',
  retryNote: 'Sending again cannot duplicate this message.',
  received: 'Received. DiMaP has your message; work has not started and nothing is complete yet.',
  queued: 'Waiting to start. This is not complete.',
  running: 'DiMaP is working on this. It is not complete yet.',
  completed: 'DiMaP has finished this step. See the conversation for the result.',
  failed: 'This did not complete. See the conversation for what happened.',
  cancelled: 'This was cancelled before it finished.',
  stoppedOperation: 'This was stopped before it finished.',
  updated: 'There is an update. Check the conversation for the current state.',
  cancel: 'Cancel this request',
  cancelRequested: 'Cancellation requested. Work already done is not undone.',
  cancelFailed: 'The cancellation could not be requested. The work may still be running.',
  historyPrevious: 'Recall an earlier message',
  historyNext: 'Next message',
  historyHint: 'Arrow Up recalls your earlier messages.',
  pointing: 'About',
  clearPointing: 'Stop referring to this',
} as const;

export type ComposerCopy = { [Key in keyof typeof composerCopy]: string };

// The composer essentials are localised (AI-written, chrome-locales.ts); the longer notices stay English.
export function composerCopyFor(locale: string): ComposerCopy {
  const chrome = chromeFor(locale);
  return chrome ? { ...composerCopy, ...chrome.composer } : composerCopy;
}
