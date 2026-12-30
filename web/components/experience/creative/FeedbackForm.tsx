'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S10 (J06-01, J06-02, M04-A06-01..03)
// Constitutional basis: C-023, C-059, C-063

import { useEffect, useState } from 'react';
import type { RealWorkArtifactItem } from '@/lib/api/real-work-types';
import type { CreativeCopy } from '@/lib/experience/creative/copy';
import { requestRevision, revisionPending } from '@/lib/experience/creative/feedback';

type Props = {
  relationshipId: string;
  copy: CreativeCopy;
  item: RealWorkArtifactItem;
  contextVersion: string | null;
  stopped?: boolean;
};

const storageKey = (relationshipId: string, artifactId: string) => `xp-revision:${relationshipId}:${artifactId}`;

// Versioned feedback: a request for a new version of this exact artifact version. It is not an approval and never publishes.
export function FeedbackForm({ relationshipId, copy, item, contextVersion, stopped }: Props) {
  const { artifactId, digest, status } = item.artifact;
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [requestedOn, setRequestedOn] = useState<string | null>(null);

  useEffect(() => {
    setRequestedOn(window.localStorage.getItem(storageKey(relationshipId, artifactId)));
  }, [relationshipId, artifactId]);

  async function send() {
    if (busy || contextVersion === null) return;
    setBusy(true);
    const outcome = await requestRevision({ relationshipId, item, contextVersion, feedback: text });
    setBusy(false);
    if (outcome.kind === 'EMPTY') return setMessage(copy.feedbackEmpty);
    if (outcome.kind === 'TOO_LONG') return setMessage(copy.feedbackTooLong);
    if (outcome.kind === 'SUPERSEDED') return setMessage(copy.feedbackSuperseded);
    const result = outcome.result;
    if (result.kind === 'ACCEPTED') {
      window.localStorage.setItem(storageKey(relationshipId, artifactId), digest);
      setRequestedOn(digest);
      setText('');
      return setMessage(copy.feedbackSent);
    }
    setMessage(
      result.kind === 'STALE'
        ? copy.feedbackStale
        : result.kind === 'STOPPED'
          ? copy.feedbackStopped
          : copy.feedbackFailed
    );
  }

  const pending = requestedOn !== null && revisionPending(requestedOn, digest);
  return (
    <section aria-label={copy.feedbackTitle} className="xp-creative-feedback">
      <h4>{copy.feedbackTitle}</h4>
      {pending ? <output>{copy.feedbackPending}</output> : null}
      <label>
        {copy.feedbackLabel}
        <textarea
          disabled={status === 'SUPERSEDED' || stopped}
          onChange={(event) => setText(event.target.value)}
          value={text}
        />
      </label>
      <p className="workbench-hint">{copy.feedbackHint}</p>
      <button
        className="secondary-link"
        disabled={busy || stopped || status === 'SUPERSEDED' || contextVersion === null}
        onClick={() => void send()}
        type="button"
      >
        {copy.feedbackSend}
      </button>
      <output aria-live="polite">{message}</output>
    </section>
  );
}
