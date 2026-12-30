'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S03 (M02-A01-01, M03-A01-01, J01-01, J01-02, D03-01, P02-A01-01, ADD-01)
// Constitutional basis: C-059, C-063

import { fillCopy } from '@/lib/native-conversation/copy';
import type { AcquisitionCopy } from '@/lib/experience/acquisition/copy';
import type { EntryState } from '@/lib/experience/acquisition/entry';
import './acquisition.css';

// The free profiling entry: no payment is asked, the server's admission message is shown as it is, and nothing here says employment.
// The start itself is the existing trial start; this draws its state and calls `onStart`.
export function FreeProfilingEntry({
  copy,
  state,
  onStart,
  profileHref,
}: {
  copy: AcquisitionCopy;
  state: EntryState;
  onStart: () => void;
  // Where a finished profile can be read, with no checkout in between.
  profileHref?: string;
}) {
  const busy = state.kind === 'STARTING';
  const message =
    state.kind === 'QUEUED'
      ? state.message || copy.freeQueuedFallback
      : state.kind === 'CLOSED'
        ? state.message || copy.freeClosedFallback
        : state.kind === 'SIGNED_OUT'
          ? copy.freeSignedOut
          : state.kind === 'REGISTER'
            ? copy.freeRegister
            : state.kind === 'FAILED'
              ? copy.freeFailed
              : '';
  const canStart = state.kind === 'READY' || state.kind === 'FAILED' || state.kind === 'QUEUED' || state.kind === 'STARTING';
  return (
    <section aria-labelledby="xa-free-title" className="xa-free">
      <h2 id="xa-free-title">{copy.freeTitle}</h2>
      <p>{copy.freeLead}</p>
      <p>{copy.freeNoPayment}</p>
      <p>{copy.freeHireAnyTime}</p>
      {state.kind === 'QUEUED' ? (
        <h3>
          {copy.freeQueuedTitle}
          {state.position !== null ? ` · ${fillCopy(copy.freeQueuedPosition, { n: state.position })}` : ''}
        </h3>
      ) : state.kind === 'CLOSED' ? (
        <h3>{copy.freeClosedTitle}</h3>
      ) : null}
      <p aria-live="polite" role="status">
        {busy ? copy.freeStarting : message}
      </p>
      {canStart ? (
        <button aria-busy={busy} disabled={busy} onClick={onStart} type="button">
          {copy.freeStart}
        </button>
      ) : null}
      {profileHref ? <a href={profileHref}>{copy.freeReadFinished}</a> : null}
    </section>
  );
}
