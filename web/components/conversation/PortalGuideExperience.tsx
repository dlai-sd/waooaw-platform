'use client';

// Implements: work-contracts/WC-096-conversational-customer-portal.md §5
// Implements: work-contracts/WC-105-auth-ui-runtime-defect-repair.md WC105-R005, WC105-R015
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R001, R011
// Constitutional basis: C-026 (Tenant Isolation), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { ArrowUp, LoaderCircle } from 'lucide-react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import type { PortalInteractionMessageV1 } from '@/lib/api/generated/models/PortalInteractionMessageV1';
import { PortalInteractionSubmissionV1FromJSON } from '@/lib/api/generated/models/PortalInteractionSubmissionV1';
import { PortalInteractionTimelinePageV1FromJSON } from '@/lib/api/generated/models/PortalInteractionTimelinePageV1';
import type { PortalInteractionSurfaceV1 } from '@/lib/api/generated/models/PortalInteractionSurfaceV1';
import { PORTAL_GUIDE_STARTERS } from '@/lib/portal-guide-starters';
import { handleComposerKey } from './composer-keys';
import { conversationCopy } from './conversation-copy';
import { guideEntries } from './guide-replies';

const draftKey = 'waooaw:conversation:portal:draft';

type PortalProblem = { code?: unknown; correlationId?: unknown };

async function guideProblem(response: Response, fallback: string): Promise<string> {
  const problem = (await response.json().catch(() => undefined)) as PortalProblem | undefined;
  const code = typeof problem?.code === 'string' ? problem.code : undefined;
  const correlationId = typeof problem?.correlationId === 'string' ? problem.correlationId : undefined;
  return [fallback, code, correlationId].filter(Boolean).join(' Reference: ');
}

export function PortalGuideExperience({
  currentSurface,
  locale = 'en-IN',
}: {
  currentSurface: PortalInteractionSurfaceV1;
  locale?: string;
}) {
  const [messages, setMessages] = useState<PortalInteractionMessageV1[]>([]);
  const [cursor, setCursor] = useState('');
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const copy = conversationCopy(locale);
  const pathname = usePathname();
  const draftField = useRef<HTMLTextAreaElement>(null);

  // One scroll area for the panel: the box grows with the text up to its own limit instead of showing a bar of its own.
  // biome-ignore lint/correctness/useExhaustiveDependencies: the box is re-measured whenever the draft changes
  useEffect(() => {
    const field = draftField.current;
    if (!field) return;
    field.style.blockSize = 'auto';
    field.style.blockSize = `${field.scrollHeight}px`;
  }, [draft]);

  useEffect(() => {
    setDraft(localStorage.getItem(draftKey) ?? '');
    fetch('/api/interactions/portal?limit=40', { cache: 'no-store' })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(await guideProblem(response, 'Guide conversation is unavailable.'));
        }
        const page = PortalInteractionTimelinePageV1FromJSON(await response.json());
        setMessages(page.items);
        setCursor(page.authoritativeCursor);
      })
      .catch((caught: unknown) =>
        setError(caught instanceof Error ? caught.message : 'Guide conversation is unavailable.')
      )
      .finally(() => setLoading(false));
  }, []);

  function updateDraft(value: string) {
    setDraft(value);
    if (value) localStorage.setItem(draftKey, value);
    else localStorage.removeItem(draftKey);
  }

  async function send(starter?: string) {
    const text = (starter ?? draft).trim();
    if (!text || sending) return;
    setSending(true);
    setError('');
    try {
      const response = await fetch('/api/interactions/portal', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          idempotencyKey: crypto.randomUUID(),
          clientMessageId: crypto.randomUUID(),
          text,
          locale,
          currentSurface,
          expectedCursor: cursor || undefined,
        }),
      });
      if (!response.ok) {
        throw new Error(await guideProblem(response, 'The Guide response is unresolved. Refresh before retrying.'));
      }
      const submission = PortalInteractionSubmissionV1FromJSON(await response.json());
      setMessages((current) => [...current, submission.customerMessage, submission.guideMessage]);
      setCursor(submission.authoritativeCursor);
      if (!starter) updateDraft('');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'The Guide response is unresolved.');
    } finally {
      setSending(false);
    }
  }

  return (
    <section className="portal-guide" aria-labelledby="portal-guide-title">
      <header>
        <h2 id="portal-guide-title">WAOOAW Guide</h2>
        <span>{currentSurface.replaceAll('_', ' ').toLowerCase()}</span>
      </header>
      <p className="scope-disclosure">
        {currentSurface === 'MARKETPLACE'
          ? 'Public catalogue discovery and catalogue previews only. The Guide cannot perform professional work or start a trial.'
          : 'Navigation and explanations only. The Guide cannot act as an employed professional.'}
      </p>
      <div className="portal-guide-timeline" aria-busy={loading} aria-live="polite">
        {loading ? (
          <p>
            <LoaderCircle aria-hidden="true" className="spin" size={18} /> Loading Guide…
          </p>
        ) : null}
        {!loading && messages.length === 0 ? (
          <p>
            {currentSurface === 'MARKETPLACE'
              ? 'Describe the outcome you need, browse professionals, or ask about published skills, limitations and trial terms.'
              : 'Ask where to find agents, alerts, billing or account settings.'}
          </p>
        ) : null}
        {guideEntries(messages, currentSurface, pathname).map(({ message, repeated, capabilities }) => (
          <article
            aria-label={message.actor === 'CUSTOMER' ? 'Your message' : 'Reply from the guide'}
            className={`guide-message guide-message-${message.actor.toLowerCase()}`}
            key={message.messageId}
          >
            {repeated ? (
              <p>{copy.sameAsBefore}</p>
            ) : (
              message.content.map((block, index) => <p key={`${message.messageId}-${index}`}>{block.text}</p>)
            )}
            {capabilities.map((capability) => (
              <Link
                className="secondary-link"
                href={capability.destination}
                key={`${message.messageId}-${capability.destination}`}
              >
                {capability.label}
              </Link>
            ))}
          </article>
        ))}
      </div>
      {error ? (
        <p className="conversation-error" role="alert">
          {error}
        </p>
      ) : null}
      <ul aria-label="Ways to start" className="guide-starters">
        {PORTAL_GUIDE_STARTERS.map((starter) => (
          <li key={starter.id}>
            <button disabled={sending} onClick={() => void send(starter.question)} type="button">
              {starter.label}
            </button>
          </li>
        ))}
      </ul>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void send();
        }}
      >
        <label className="visually-hidden" htmlFor="portal-guide-draft">
          Ask the Guide
        </label>
        <div className="portal-guide-composer">
          <textarea
            id="portal-guide-draft"
            maxLength={4000}
            onChange={(event) => updateDraft(event.target.value)}
            onKeyDown={(event) =>
              handleComposerKey(event, { value: draft, setValue: updateDraft, send: () => void send() })
            }
            placeholder="Where can I review my agents?"
            ref={draftField}
            rows={1}
            value={draft}
          />
          <button
            aria-label="Send"
            className="send-command"
            disabled={!draft.trim() || sending}
            title="Send"
            type="submit"
          >
            {sending ? (
              <LoaderCircle aria-hidden="true" className="spin" size={18} />
            ) : (
              <ArrowUp aria-hidden="true" size={18} />
            )}
          </button>
        </div>
        <p className="composer-hint">{copy.enterHint}</p>
      </form>
    </section>
  );
}
