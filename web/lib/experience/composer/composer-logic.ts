'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05, S06 (WC232-R005, EA-1 Option A)
// Constitutional basis: C-001, C-049, C-059, C-063

import {
  newIdempotencyKey,
  submitContribution,
  type ContributionResult,
  type InteractionEnvelope,
} from '@/lib/experience/envelope';
import type { ComposerCopy } from './composer-copy';

// The composer never names a skill and never offers a menu: the server resolves it. `contextSource` supplies the
// authoritative interaction context version (the web has no proxy for it yet; see capture/wp3a.md gap 1).
export type ContextSource = () => Promise<{ contextVersion: string } | null>;

export type PointedSubject = { subjectId: string; subjectVersion: string; contextKey: string; label?: string };

// One typed message. Retrying reuses the same key, so the server replays it instead of running it twice.
export type Attempt = { clientMessageId: string; idempotencyKey: string; text: string };

export const newAttempt = (text: string): Attempt => ({
  clientMessageId: crypto.randomUUID(),
  idempotencyKey: newIdempotencyKey(),
  text,
});

export type SendOutcome =
  | { kind: 'ACCEPTED'; operationId: string; replayed: boolean; contextVersion: string }
  | { kind: 'CLARIFY' }
  | { kind: 'NOT_READY'; title: string }
  | { kind: 'STOPPED' }
  | {
      kind: 'FAILED';
      reason: 'NOT_ACCESSIBLE' | 'SIGNED_OUT' | 'INVALID' | 'CONFLICT' | 'CONTEXT' | 'UNAVAILABLE';
      retryable: boolean;
    };

type SendInput = {
  relationshipId: string;
  attempt: Attempt;
  contextSource: ContextSource;
  contextVersion?: string;
  subject?: PointedSubject;
  locale?: string;
  submit?: (envelope: InteractionEnvelope) => Promise<ContributionResult>;
};

// A pointed subject carries its own version; without one the contribution is about the relationship itself, so no setup
// step precedes direction (ADD-10).
function envelopeFor(input: SendInput, contextVersion: string): InteractionEnvelope {
  const { subject, attempt } = input;
  return {
    relationshipId: input.relationshipId,
    subject: subject
      ? { subjectId: subject.subjectId, subjectVersion: subject.subjectVersion }
      : { subjectId: input.relationshipId, subjectVersion: contextVersion },
    contextVersion,
    idempotencyKey: attempt.idempotencyKey,
    locale: input.locale ?? 'en',
    contributionKind: 'TEXT',
    ...(subject ? { contextKey: subject.contextKey } : {}),
    text: attempt.text,
  };
}

const failed = (reason: Extract<SendOutcome, { kind: 'FAILED' }>['reason'], retryable: boolean): SendOutcome => ({
  kind: 'FAILED',
  reason,
  retryable,
});

function outcomeOf(result: ContributionResult, contextVersion: string): SendOutcome | 'STALE' {
  switch (result.kind) {
    case 'ACCEPTED':
      return { kind: 'ACCEPTED', operationId: result.operationId, replayed: result.replayed, contextVersion };
    case 'STALE':
      return 'STALE';
    case 'STOPPED':
      return { kind: 'STOPPED' };
    case 'SKILL_SELECTION_REQUIRED':
      return { kind: 'CLARIFY' };
    case 'NOT_READY':
      return { kind: 'NOT_READY', title: result.title };
    case 'NOT_ACCESSIBLE':
      return failed('NOT_ACCESSIBLE', false);
    case 'SIGNED_OUT':
      return failed('SIGNED_OUT', false);
    case 'INVALID':
      return failed('INVALID', false);
    case 'IDEMPOTENCY_CONFLICT':
      return failed('CONFLICT', false);
    case 'UNAVAILABLE':
      return failed('UNAVAILABLE', result.retryable);
  }
}

// The intent-first send path (S05). A stale context is refreshed once and the same attempt is sent again with the same
// key; the draft is the caller's and is never touched here.
export async function sendIntent(input: SendInput): Promise<SendOutcome> {
  const submit = input.submit ?? ((envelope: InteractionEnvelope) => submitContribution(envelope));
  let contextVersion = input.contextVersion;
  if (!contextVersion) {
    const fresh = await input.contextSource().catch(() => null);
    if (!fresh?.contextVersion) return failed('CONTEXT', true);
    contextVersion = fresh.contextVersion;
  }
  const first = outcomeOf(await submit(envelopeFor(input, contextVersion)), contextVersion);
  if (first !== 'STALE') return first;
  const refreshed = await input.contextSource().catch(() => null);
  if (!refreshed?.contextVersion || refreshed.contextVersion === contextVersion) return failed('CONTEXT', true);
  const second = outcomeOf(await submit(envelopeFor(input, refreshed.contextVersion)), refreshed.contextVersion);
  return second === 'STALE' ? failed('CONTEXT', true) : second;
}

export type Notice = { tone: 'info' | 'error'; text: string; retry?: boolean };

// One business-language sentence per refusal. SELECTION_REQUIRED is a single clarification, never a menu.
export function noticeFor(outcome: SendOutcome, copy: ComposerCopy): Notice | null {
  switch (outcome.kind) {
    case 'ACCEPTED':
      return null;
    case 'CLARIFY':
      return { tone: 'info', text: copy.clarify };
    case 'NOT_READY':
      return { tone: 'info', text: outcome.title };
    case 'STOPPED':
      return { tone: 'error', text: copy.stoppedNotice };
    case 'FAILED': {
      const text = {
        NOT_ACCESSIBLE: copy.notAccessible,
        SIGNED_OUT: copy.signedOut,
        INVALID: copy.invalid,
        CONFLICT: copy.conflict,
        CONTEXT: copy.contextRefresh,
        UNAVAILABLE: copy.unavailable,
      }[outcome.reason];
      return { tone: 'error', text, retry: outcome.retryable };
    }
  }
}

export type ProcessingState = 'NOT_STARTED' | 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED' | 'STOPPED';

// What the professional is doing, from the canonical processing state. Acceptance, queueing and running are never worded
// as complete (ADD-36); with no state yet the message is only "received".
export function operationLine(state: ProcessingState | undefined, copy: ComposerCopy): string {
  switch (state) {
    case 'QUEUED':
      return copy.queued;
    case 'RUNNING':
      return copy.running;
    case 'COMPLETED':
      return copy.completed;
    case 'FAILED':
      return copy.failed;
    case 'CANCELLED':
      return copy.cancelled;
    case 'STOPPED':
      return copy.stoppedOperation;
    default:
      return copy.received;
  }
}

export const isOpenOperation = (state: ProcessingState | undefined): boolean =>
  state === undefined || state === 'NOT_STARTED' || state === 'QUEUED' || state === 'RUNNING';

// Cancellation reuses the existing conversation route; nothing new is invented. Returns whether it was requested.
export async function cancelOperation(
  relationshipId: string,
  executionId: string,
  fetcher: typeof fetch = fetch
): Promise<boolean> {
  try {
    const response = await fetcher(`/api/conversations/${encodeURIComponent(relationshipId)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'cancel', executionId, idempotencyKey: newIdempotencyKey() }),
    });
    return response.ok;
  } catch {
    return false;
  }
}

// Only types the server admits are accepted. With none admitted, nothing is ever read or sent (M02-A09-01).
export type AttachmentVerdict = { ok: true } | { ok: false; reason: 'NONE_ADMITTED' | 'UNSUPPORTED' };

export function evaluateAttachment(file: { type: string }, admittedTypes: readonly string[]): AttachmentVerdict {
  if (admittedTypes.length === 0) return { ok: false, reason: 'NONE_ADMITTED' };
  return admittedTypes.includes(file.type) ? { ok: true } : { ok: false, reason: 'UNSUPPORTED' };
}

export type UploadResult = 'ADDED' | 'QUARANTINE_FAILED' | 'FAILED';

export function uploadNotice(result: UploadResult, copy: ComposerCopy): Notice {
  if (result === 'ADDED') return { tone: 'info', text: copy.attachAdded };
  return { tone: 'error', text: result === 'QUARANTINE_FAILED' ? copy.attachQuarantineFailed : copy.attachFailed };
}

// Sent messages, newest last, for Arrow Up recall (COMP-15). Kept on this device only.
const HISTORY_LIMIT = 20;
export const historyKey = (relationshipId: string) => `waooaw:conversation:${relationshipId}:history`;

export function readHistory(storage: Pick<Storage, 'getItem'>, relationshipId: string): string[] {
  try {
    const parsed: unknown = JSON.parse(storage.getItem(historyKey(relationshipId)) ?? '[]');
    return Array.isArray(parsed) ? parsed.filter((item): item is string => typeof item === 'string') : [];
  } catch {
    return [];
  }
}

export function appendHistory(
  storage: Pick<Storage, 'getItem' | 'setItem'>,
  relationshipId: string,
  text: string
): string[] {
  const next = [...readHistory(storage, relationshipId).filter((item) => item !== text), text].slice(-HISTORY_LIMIT);
  try {
    storage.setItem(historyKey(relationshipId), JSON.stringify(next));
  } catch {
    // Storage may be full or blocked; history is a convenience, the message is already sent.
  }
  return next;
}

// Moves through history. `cursor` counts back from the newest (0 = nothing recalled). Returns the new cursor and text.
export function stepHistory(history: readonly string[], cursor: number, direction: 'previous' | 'next') {
  const next = direction === 'previous' ? Math.min(cursor + 1, history.length) : Math.max(cursor - 1, 0);
  return { cursor: next, text: next === 0 ? '' : history[history.length - next] };
}
