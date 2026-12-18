'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003, WC205-R011
// Implements: architecture/reference/ux/wc-034-implementation-decomposition.md §F3 Conversation Core
// Constitutional basis: C-001 (Human Override), C-023 (Evidence First), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import {
  ArrowUp,
  Ban,
  Check,
  CircleAlert,
  CircleCheck,
  Clock3,
  LoaderCircle,
  RotateCcw,
  Send,
  Square,
  WifiOff,
} from 'lucide-react';
import { useCallback, useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import type { ConversationMessageV1 } from '@/lib/api/generated/models/ConversationMessageV1';
import { ConversationExecutionStatusV1FromJSON } from '@/lib/api/generated/models/ConversationExecutionStatusV1';
import { ConversationReconciliationOutcomeV1FromJSON } from '@/lib/api/generated/models/ConversationReconciliationOutcomeV1';
import type { ConversationStreamEventV1 } from '@/lib/api/generated/models/ConversationStreamEventV1';
import { ConversationSubmissionV1FromJSON } from '@/lib/api/generated/models/ConversationSubmissionV1';
import {
  ConversationTimelinePageV1FromJSON,
  type ConversationTimelinePageV1,
} from '@/lib/api/generated/models/ConversationTimelinePageV1';
import type { GovernedConversationCardV1 } from '@/lib/api/generated/models/GovernedConversationCardV1';
import { VoiceMic, type VoiceNote } from './VoiceMic';
import { CelebrationSwitch, ConversationNotices } from './ConversationNotices';
import { ExpertIdentity } from '@/components/customer-workbench/ExpertIdentity';
import { subscribeDrafts } from '@/lib/conversation/notices';
import {
  currentActiveTab,
  currentPointTarget,
  publishConversationActivity,
  publishOutputDeclared,
  publishOwnerMessage,
  setPointTarget,
  subscribeTurnRequest,
} from '@/lib/conversation-events';
import { fill, useExperienceCopy } from '@/lib/workbench/experience-copy';

// WC205-R011: two or more of the customer's messages in a row that the professional could not process are shown as one calm
// line with the means to send the last one again. Nothing is hidden for good: "Show details" lists every message and its
// status. This changes how the failure is shown, not what is recorded, and does nothing about the cause.
export interface FailedRun {
  key: string;
  first: string;
  ids: string[];
  customers: number;
  lastCustomerText: string;
}

export function failedRuns(messages: ConversationMessageV1[]): FailedRun[] {
  const runs: FailedRun[] = [];
  let current: ConversationMessageV1[] = [];
  const flush = () => {
    const customers = current.filter((message) => message.actor === 'CUSTOMER');
    if (customers.length >= 2)
      runs.push({
        key: current[0].messageId,
        first: current[0].messageId,
        ids: current.map((message) => message.messageId),
        customers: customers.length,
        lastCustomerText: customers[customers.length - 1].content.map((block) => block.text).join('\n'),
      });
    current = [];
  };
  for (const message of messages) {
    if (message.processingState === 'FAILED') current.push(message);
    else flush();
  }
  flush();
  return runs;
}

interface QueuedContribution {
  clientMessageId: string;
  idempotencyKey: string;
  skillId: string;
  text: string;
  // WC220-R013: the output piece the customer pointed at; the page sends it with this turn only.
  pointTarget?: { outputId: string; targetId: string };
  // WC220-R060: the native tab the customer was on when the message went out.
  activeTab?: 'INDUCT' | 'GOALS' | 'OPERATIONS';
}

interface ConversationSkill {
  skillId: string;
  skillVersion: string;
  basis?: 'CUSTOMER_ACCEPTED' | 'TRIAL_ADVISORY_DEFAULT';
}

interface SkillDecisionsPayload {
  skills?: ConversationSkill[];
  conversationSkills?: ConversationSkill[];
  conversationSkillsReason?: string | null;
}

function skillsUnavailableMessage(reason: string) {
  return reason === 'NO_ACCEPTED_SKILL'
    ? 'No accepted Skills are available for this professional yet.'
    : 'This professional cannot take messages in your Trial yet.';
}

interface ConversationExperienceProps {
  relationshipId: string;
  locale?: string;
  /** The language the customer works in; decides whether the mic is offered (English, Hindi and Marathi only). */
  voiceLocale?: string;
  relationshipStopped?: boolean;
  variant?: 'workbench';
  heading?: string;
  aboveComposer?: ReactNode;
}

type ConnectionState = 'connecting' | 'live' | 'offline' | 'reconnecting' | 'stopped';

function storageKey(relationshipId: string, kind: 'draft' | 'outbox') {
  return `waooaw:conversation:${relationshipId}:${kind}`;
}

function retryKey(relationshipId: string, messageId: string) {
  return `waooaw:conversation:${relationshipId}:retry:${messageId}`;
}

function cancellationKey(relationshipId: string, executionId: string) {
  return `waooaw:conversation:${relationshipId}:cancel:${executionId}`;
}

function streamCursorKey(relationshipId: string) {
  return `waooaw:conversation:${relationshipId}:stream-cursor`;
}

function mergeMessages(current: ConversationMessageV1[], incoming: ConversationMessageV1[]) {
  const canonical = new Map(current.map((message) => [message.messageId, message]));
  for (const message of incoming) canonical.set(message.messageId, message);
  return [...canonical.values()].sort((left, right) => left.sequence - right.sequence);
}

async function readProblem(response: Response): Promise<string> {
  const body = (await response.json().catch(() => undefined)) as { title?: unknown } | undefined;
  return typeof body?.title === 'string'
    ? body.title
    : 'The conversation outcome is unknown. Reconnect before retrying.';
}

const SKILL_REQUIRED_TITLE = 'Enable a skill first.';
const EVIDENCE_RECHECK_MS = 8000;
const EVIDENCE_RECHECK_LIMIT = 8;

class SendRefused extends Error {
  constructor(
    message: string,
    readonly status: number
  ) {
    super(message);
  }

  // A 4xx other than timeout or rate limit is a definite refusal: the message was not accepted.
  get definite() {
    return this.status >= 400 && this.status < 500 && this.status !== 408 && this.status !== 429;
  }
}

async function consumeEventStream(response: Response, onEvent: (event: ConversationStreamEventV1) => Promise<void>) {
  if (!response.body) throw new Error('Conversation stream has no readable body.');
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    buffer += decoder.decode(value, { stream: !done }).replaceAll('\r\n', '\n');
    let boundary = buffer.indexOf('\n\n');
    while (boundary >= 0) {
      const block = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      const data = block
        .split('\n')
        .filter((line) => line.startsWith('data:'))
        .map((line) => line.slice(5).trimStart())
        .join('\n');
      if (data) await onEvent(JSON.parse(data) as ConversationStreamEventV1);
      boundary = buffer.indexOf('\n\n');
    }
    if (done) return;
  }
}

function Card({
  card,
  canRetry,
  onRetry,
}: {
  card: GovernedConversationCardV1;
  canRetry: boolean;
  onRetry: () => void;
}) {
  const detail =
    card.cardType === 'ACTION'
      ? card.goal
      : card.cardType === 'PLAN'
        ? `${card.goal} · ${card.progressState}`
        : card.cardType === 'DELIVERABLE'
          ? `${card.title} · ${card.deliverableState}`
          : `${card.decisionState} · ${card.authorityImpact}`;

  return (
    <article
      className={`conversation-card conversation-card-${card.cardType.toLowerCase()}`}
      aria-label={`${card.cardType.toLowerCase()} card`}
    >
      <div className="conversation-card-heading">
        <span>{card.cardType}</span>
        <strong>{card.state}</strong>
      </div>
      <p>{detail}</p>
      <dl>
        <div>
          <dt>Owner</dt>
          <dd>{card.owner}</dd>
        </div>
        <div>
          <dt>Effect</dt>
          <dd>{card.effect}</dd>
        </div>
      </dl>
      {card.commands.length > 0 ? (
        <div className="card-commands" aria-label="Card commands">
          {card.commands.map((command) =>
            (() => {
              const supported = card.cardType !== 'PLAN' && command.commandId === 'RETRY_MESSAGE' && canRetry;
              const enabled = command.availability === 'AVAILABLE' && supported;
              return (
                <button
                  disabled={!enabled}
                  key={command.commandId}
                  onClick={enabled ? onRetry : undefined}
                  title={
                    enabled
                      ? undefined
                      : (command.unavailableReason ?? 'This command is not available in the current release.')
                  }
                  type="button"
                >
                  {command.availability === 'COMPLETED' ? <Check aria-hidden="true" size={16} /> : null}
                  {command.label}
                </button>
              );
            })()
          )}
        </div>
      ) : null}
    </article>
  );
}

// WC197-R011: when delivery, processing and evidence are all in order the message shows one quiet check; anything else is
// said in words. Every label stays in the page for screen readers.
function MessageStatus({ message }: { message: ConversationMessageV1 }) {
  const delivery =
    message.deliveryState === 'ACCEPTED'
      ? { icon: CircleCheck, label: 'Accepted by WAOOAW', ok: true }
      : message.deliveryState === 'LOCAL_ONLY'
        ? { icon: Clock3, label: 'Unsent on this device', ok: false }
        : {
            icon: CircleAlert,
            label: message.deliveryState === 'FAILED' ? 'Send failed' : 'Send outcome unresolved',
            ok: false,
          };
  const processing =
    message.processingState === 'RUNNING' || message.processingState === 'QUEUED'
      ? { icon: LoaderCircle, label: 'Professional processing', ok: false }
      : message.processingState === 'COMPLETED'
        ? { icon: Check, label: 'Professional response complete', ok: true }
        : {
            icon: Ban,
            label: `Professional processing ${message.processingState.toLowerCase()}`,
            ok: false,
          };
  const evidence =
    message.evidenceState === 'RECORDED' && Boolean(message.evidenceRecordId)
      ? { icon: CircleCheck, label: 'Evidence recorded', className: 'recorded', ok: true }
      : message.evidenceState === 'RECORDED'
        ? {
            icon: CircleAlert,
            label: 'Evidence pending verification',
            className: 'pending',
            ok: false,
          }
        : message.evidenceState === 'PENDING'
          ? { icon: Clock3, label: 'Evidence pending', className: 'pending', ok: false }
          : {
              icon: CircleAlert,
              label: `Evidence ${message.evidenceState.toLowerCase().replaceAll('_', ' ')}`,
              className: '',
              ok: false,
            };
  const items = [{ ...delivery, className: '' }, { ...processing, className: '' }, evidence];
  const allOk = items.every((item) => item.ok);

  return (
    <div className="message-status" aria-label="Message status" data-state={allOk ? 'ok' : 'attention'}>
      {allOk ? <CircleCheck aria-hidden="true" className="message-status-ok" size={14} /> : null}
      {items.map(({ icon: Icon, label, className, ok }) => (
        <span className={`${className}${ok ? ' visually-hidden' : ''}`.trim()} key={label} title={label}>
          {ok ? null : <Icon aria-hidden="true" size={15} />}
          {label}
        </span>
      ))}
    </div>
  );
}

export function ConversationExperience({
  relationshipId,
  locale = 'en-IN',
  voiceLocale: voiceLanguage = 'en-IN',
  relationshipStopped = false,
  variant,
  heading,
  aboveComposer,
}: ConversationExperienceProps) {
  const workbench = variant === 'workbench';
  const copy = useExperienceCopy();
  const [openRuns, setOpenRuns] = useState<Record<string, boolean>>({});
  const [voiceNote, setVoiceNote] = useState<VoiceNote>(null);
  const [messages, setMessages] = useState<ConversationMessageV1[]>([]);
  const [authoritativeCursor, setAuthoritativeCursor] = useState('');
  const [nextCursor, setNextCursor] = useState<string>();
  const [unreadBoundary, setUnreadBoundary] = useState<string>();
  const [draft, setDraft] = useState('');
  const [conversationSkills, setConversationSkills] = useState<ConversationSkill[]>([]);
  const [skillsReason, setSkillsReason] = useState<string>();
  const [skillsLoaded, setSkillsLoaded] = useState(false);
  const [selectedSkillId, setSelectedSkillId] = useState('');
  const [queued, setQueued] = useState<QueuedContribution>();
  const [executionId, setExecutionId] = useState<string>();
  const [connection, setConnection] = useState<ConnectionState>(relationshipStopped ? 'stopped' : 'connecting');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [recoveringMessageId, setRecoveringMessageId] = useState<string>();
  const [error, setError] = useState('');
  const [announcement, setAnnouncement] = useState('');
  const draftField = useRef<HTMLTextAreaElement>(null);

  // WC205-R007: a page may put a request in the box ("let me fill what I can"); the customer reads it and sends it.
  // biome-ignore lint/correctness/useExhaustiveDependencies: updateDraft only sets state and storage for this relationship
  useEffect(() => {
    if (!workbench) return undefined;
    return subscribeDrafts((text) => {
      updateDraft(text);
      window.setTimeout(() => draftField.current?.focus(), 0);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [workbench, relationshipId]);

  // WC220-R034: the native page may ask for one turn in the customer's name ("confirm our 90 days"). It goes through the same send
  // path as typing; a draft the customer is writing is never overwritten or sent, the request is put in the box instead.
  const sendRef = useRef<(request: { text: string }) => void>(() => undefined);
  sendRef.current = (next) => void sendMessage(next);
  // biome-ignore lint/correctness/useExhaustiveDependencies: sendRef always points at the latest sendMessage
  useEffect(() => {
    if (!workbench) return undefined;
    return subscribeTurnRequest((request) => {
      if (draft.trim()) {
        updateDraft(request.text);
        return;
      }
      sendRef.current(request);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [workbench, relationshipId, draft]);

  // biome-ignore lint/correctness/useExhaustiveDependencies: the field is re-measured whenever the draft changes
  useEffect(() => {
    const field = draftField.current;
    if (!workbench || !field) return;
    field.style.blockSize = 'auto';
    field.style.blockSize = `${field.scrollHeight}px`;
  }, [draft, workbench]);

  useEffect(() => {
    let active = true;
    fetch(`/api/relationships/${encodeURIComponent(relationshipId)}/skill-decisions`, { cache: 'no-store' })
      .then(async (response) => {
        if (!response.ok) throw new Error(await readProblem(response));
        return response.json() as Promise<SkillDecisionsPayload>;
      })
      .then((payload) => {
        const skills = Array.isArray(payload.conversationSkills) ? payload.conversationSkills : payload.skills;
        if (!active || !Array.isArray(skills)) return;
        setConversationSkills(skills);
        setSkillsReason(skills.length ? undefined : (payload.conversationSkillsReason ?? 'NO_ACCEPTED_SKILL'));
        setSkillsLoaded(true);
        setSelectedSkillId((current) =>
          skills.some((skill) => skill.skillId === current) ? current : skills.length === 1 ? skills[0].skillId : ''
        );
      })
      .catch(
        (caught: unknown) =>
          active && setError(caught instanceof Error ? caught.message : 'Accepted Skills are unavailable.')
      );
    return () => {
      active = false;
    };
  }, [relationshipId]);

  useEffect(() => {
    const stopped = (event: Event) => {
      if ((event as CustomEvent<{ relationshipId?: string }>).detail?.relationshipId !== relationshipId) return;
      setConnection('stopped');
      setAnnouncement('Emergency Stop confirmed. Conversation commands are disabled.');
    };
    window.addEventListener('waooaw:relationship-stopped', stopped);
    return () => window.removeEventListener('waooaw:relationship-stopped', stopped);
  }, [relationshipId]);

  const fetchTimeline = useCallback(
    async (options?: { cursor?: string; afterCursor?: string; refresh?: boolean }) => {
      const search = new URLSearchParams({ limit: '40' });
      if (options?.cursor) search.set('cursor', options.cursor);
      if (options?.afterCursor) search.set('afterCursor', options.afterCursor);
      const response = await fetch(`/api/conversations/${encodeURIComponent(relationshipId)}?${search}`, {
        cache: 'no-store',
      });
      if (!response.ok) throw new Error(await readProblem(response));
      const page = ConversationTimelinePageV1FromJSON(await response.json());
      setMessages((current) =>
        mergeMessages(options?.cursor || options?.afterCursor || options?.refresh ? current : [], page.items)
      );
      if (options?.refresh) return page;
      setAuthoritativeCursor(page.authoritativeCursor);
      setNextCursor(page.nextCursor);
      // The boundary is set once, when the conversation opens; messages that arrive while it is open are never "unread".
      const opening = !options?.cursor && !options?.afterCursor;
      if (opening) setUnreadBoundary(page.unreadBoundaryMessageId);
      const lastVisible = page.items.at(-1);
      if (page.unreadBoundaryMessageId && lastVisible) {
        void fetch(`/api/conversations/${encodeURIComponent(relationshipId)}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            action: 'read',
            idempotencyKey: crypto.randomUUID(),
            lastVisibleMessageId: lastVisible.messageId,
            authoritativeCursor: page.authoritativeCursor,
          }),
        });
      }
      return page;
    },
    [relationshipId]
  );

  const evidenceWaitingFor = messages
    .filter(
      (message) =>
        message.actor === 'PROFESSIONAL' &&
        (message.processingState === 'COMPLETED' || message.processingState === 'FAILED') &&
        message.evidenceState === 'PENDING'
    )
    .map((message) => message.messageId)
    .join(',');
  const [evidenceRechecks, setEvidenceRechecks] = useState({ waitingFor: '', count: 0 });

  // The Constitutional Engine records a finished reply a few seconds after it is saved, so re-read the latest
  // messages a bounded number of times until the label can say "Evidence recorded".
  useEffect(() => {
    if (!evidenceWaitingFor || relationshipStopped) return;
    const count = evidenceRechecks.waitingFor === evidenceWaitingFor ? evidenceRechecks.count : 0;
    if (count >= EVIDENCE_RECHECK_LIMIT) return;
    const timer = setTimeout(() => {
      setEvidenceRechecks({ waitingFor: evidenceWaitingFor, count: count + 1 });
      void fetchTimeline({ refresh: true }).catch(() => setConnection('reconnecting'));
    }, EVIDENCE_RECHECK_MS);
    return () => clearTimeout(timer);
  }, [evidenceWaitingFor, evidenceRechecks, fetchTimeline, relationshipStopped]);

  const submit = useCallback(
    async (contribution: QueuedContribution, cursor: string) => {
      if (!navigator.onLine) {
        setConnection('offline');
        return;
      }
      setSending(true);
      setError('');
      try {
        const response = await fetch(`/api/conversations/${encodeURIComponent(relationshipId)}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            action: 'send',
            ...contribution,
            locale,
            expectedCursor: cursor || undefined,
          }),
        });
        if (!response.ok) throw new SendRefused(await readProblem(response), response.status);
        const submission = ConversationSubmissionV1FromJSON(await response.json());
        setMessages((current) =>
          mergeMessages(
            current.filter((item) => item.messageId !== contribution.clientMessageId),
            [submission.message]
          )
        );
        setAuthoritativeCursor(submission.authoritativeCursor);
        setExecutionId(submission.executionId);
        localStorage.setItem(retryKey(relationshipId, submission.message.messageId), contribution.idempotencyKey);
        localStorage.removeItem(storageKey(relationshipId, 'outbox'));
        localStorage.removeItem(storageKey(relationshipId, 'draft'));
        setQueued(undefined);
        setDraft('');
        publishConversationActivity('sent');
        publishOwnerMessage(contribution.text);
        setAnnouncement('Message accepted. Professional processing is pending.');
      } catch (caught) {
        const message = caught instanceof Error ? caught.message : 'The send outcome is unknown.';
        setError(message);
        if (caught instanceof SendRefused && caught.definite) {
          // Nothing was stored: release the composer and keep the draft so the customer can fix and resend.
          localStorage.removeItem(storageKey(relationshipId, 'outbox'));
          setQueued(undefined);
          setMessages((current) => current.filter((item) => item.messageId !== contribution.clientMessageId));
          return;
        }
        setMessages((current) =>
          current.map((item) =>
            item.messageId === contribution.clientMessageId ? { ...item, deliveryState: 'UNRESOLVED' } : item
          )
        );
        // The server may have stored the message before the failure; adopt it so Send is not stuck.
        const page = await fetchTimeline({ afterCursor: cursor || undefined }).catch(() => undefined);
        if (page?.items.some((item) => item.clientMessageId === contribution.clientMessageId)) {
          localStorage.removeItem(storageKey(relationshipId, 'outbox'));
          localStorage.removeItem(storageKey(relationshipId, 'draft'));
          setQueued(undefined);
          setDraft('');
          setMessages((current) => current.filter((item) => item.messageId !== contribution.clientMessageId));
        }
      } finally {
        setSending(false);
      }
    },
    [fetchTimeline, locale, relationshipId]
  );

  const reconcileContribution = useCallback(
    async (contribution: QueuedContribution, page: ConversationTimelinePageV1) => {
      const canonical = page.items.find((item) => item.clientMessageId === contribution.clientMessageId);
      if (canonical) {
        localStorage.removeItem(storageKey(relationshipId, 'outbox'));
        localStorage.removeItem(storageKey(relationshipId, 'draft'));
        setQueued(undefined);
        setDraft('');
        setAnnouncement('Message reconciled with the authoritative timeline.');
        return;
      }
      await submit(contribution, page.authoritativeCursor);
    },
    [relationshipId, submit]
  );

  useEffect(() => {
    let active = true;
    const savedDraft = localStorage.getItem(storageKey(relationshipId, 'draft')) ?? '';
    const savedOutbox = localStorage.getItem(storageKey(relationshipId, 'outbox'));
    setDraft(savedDraft);
    setQueued(savedOutbox ? (JSON.parse(savedOutbox) as QueuedContribution) : undefined);
    setLoading(true);
    fetchTimeline()
      .then((page) => {
        if (!active || !savedOutbox || !navigator.onLine) return;
        return reconcileContribution(JSON.parse(savedOutbox) as QueuedContribution, page);
      })
      .catch(
        (caught: unknown) => active && setError(caught instanceof Error ? caught.message : 'Conversation unavailable.')
      )
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [fetchTimeline, reconcileContribution, relationshipId]);

  useEffect(() => {
    if (relationshipStopped) {
      setConnection('stopped');
      return;
    }
    let disposed = false;
    let controller: AbortController | undefined;
    let retryTimer: ReturnType<typeof setTimeout> | undefined;
    let cursorExpiryReconciled = false;
    const streamUrl = `/api/conversations/${encodeURIComponent(relationshipId)}/stream`;

    const scheduleReconnect = () => {
      if (disposed) return;
      setConnection(navigator.onLine ? 'reconnecting' : 'offline');
      retryTimer = setTimeout(() => void connect(), 1000);
    };

    const handleEvent = async (event: ConversationStreamEventV1) => {
      if (event.eventId) localStorage.setItem(streamCursorKey(relationshipId), event.eventId);
      if (event.eventType === 'heartbeat') return;
      // WC220: an additive event, not part of the generated event list; the native page draws it and nothing else changes.
      if ((event.eventType as string) === 'output.declared') {
        publishOutputDeclared(event.data);
        return;
      }

      if (['message.completed', 'message.failed', 'stream.cancelled', 'stop.applied'].includes(event.eventType)) {
        publishConversationActivity('done');
        setExecutionId((current) => {
          const terminalExecutionId = event.executionId ?? current;
          if (terminalExecutionId) localStorage.removeItem(cancellationKey(relationshipId, terminalExecutionId));
          return !event.executionId || event.executionId === current ? undefined : current;
        });
      } else if (event.executionId) {
        setExecutionId(event.executionId);
      }

      if (event.eventType === 'stop.applied') {
        setConnection('stopped');
        setAnnouncement('Emergency Stop applied. Stream rendering stopped.');
        controller?.abort();
        return;
      }
      if (event.eventType === 'reconciliation.required') {
        localStorage.removeItem(streamCursorKey(relationshipId));
        await fetchTimeline();
        controller?.abort();
        if (!disposed) void connect();
        return;
      }
      if (event.eventType === 'response.delta' && 'appendText' in event.data) {
        setAnnouncement(`Professional response updating: ${event.data.appendText}`);
      }
      await fetchTimeline().catch(() => setConnection('reconnecting'));
    };

    const connect = async () => {
      controller = new AbortController();
      const lastEventId = localStorage.getItem(streamCursorKey(relationshipId));
      const headers = new Headers({ Accept: 'text/event-stream' });
      if (lastEventId) headers.set('Last-Event-ID', lastEventId);
      try {
        const response = await fetch(streamUrl, {
          cache: 'no-store',
          headers,
          signal: controller.signal,
        });
        if (response.status === 410) {
          if (cursorExpiryReconciled) {
            setError('Conversation stream history remains unavailable after reconciliation.');
            return;
          }
          cursorExpiryReconciled = true;
          localStorage.removeItem(streamCursorKey(relationshipId));
          await fetchTimeline();
          if (!disposed) void connect();
          return;
        }
        if (response.status === 423) {
          setConnection('stopped');
          setAnnouncement('Emergency Stop remains active. Stream reconnect is paused.');
          return;
        }
        if (!response.ok) {
          scheduleReconnect();
          return;
        }
        cursorExpiryReconciled = false;
        setConnection('live');
        await consumeEventStream(response, handleEvent);
        scheduleReconnect();
      } catch (caught) {
        if (caught instanceof DOMException && caught.name === 'AbortError') return;
        scheduleReconnect();
      }
    };

    void connect();
    return () => {
      disposed = true;
      if (retryTimer) clearTimeout(retryTimer);
      controller?.abort();
    };
  }, [fetchTimeline, relationshipId, relationshipStopped]);

  useEffect(() => {
    const reconnect = () => {
      setConnection('reconnecting');
      void fetchTimeline({ afterCursor: authoritativeCursor || undefined })
        .then((page) => (queued ? reconcileContribution(queued, page) : undefined))
        .catch((caught: unknown) => setError(caught instanceof Error ? caught.message : 'Reconciliation failed.'));
    };
    const offline = () => setConnection('offline');
    window.addEventListener('online', reconnect);
    window.addEventListener('offline', offline);
    return () => {
      window.removeEventListener('online', reconnect);
      window.removeEventListener('offline', offline);
    };
  }, [authoritativeCursor, fetchTimeline, queued, reconcileContribution]);

  function updateDraft(value: string) {
    setDraft(value);
    if (value) localStorage.setItem(storageKey(relationshipId, 'draft'), value);
    else localStorage.removeItem(storageKey(relationshipId, 'draft'));
  }

  function draftKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (!workbench || event.key !== 'Enter' || event.nativeEvent.isComposing) return;
    if (event.altKey) {
      event.preventDefault();
      const field = event.currentTarget;
      const caret = field.selectionStart + 1;
      updateDraft(`${draft.slice(0, field.selectionStart)}\n${draft.slice(field.selectionEnd)}`);
      requestAnimationFrame(() => field.setSelectionRange(caret, caret));
      return;
    }
    if (event.shiftKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    if (connection !== 'stopped') void sendMessage();
  }

  async function sendMessage(request?: { text: string; pointTarget?: { outputId: string; targetId: string } }) {
    const text = (request?.text ?? draft).trim();
    if (!text || !selectedSkillId || sending || queued) return;
    const point = request ? request.pointTarget : currentPointTarget();
    const tab = currentActiveTab();
    const contribution = {
      clientMessageId: crypto.randomUUID(),
      idempotencyKey: crypto.randomUUID(),
      skillId: selectedSkillId,
      text,
      ...(point ? { pointTarget: { outputId: point.outputId, targetId: point.targetId } } : {}),
      ...(tab ? { activeTab: tab } : {}),
    };
    localStorage.setItem(storageKey(relationshipId, 'outbox'), JSON.stringify(contribution));
    setQueued(contribution);
    if (point) setPointTarget(null, 'sent');
    setMessages((current) =>
      mergeMessages(current, [
        {
          schemaVersion: '1.0',
          messageId: contribution.clientMessageId,
          relationshipId,
          sequence: (current.at(-1)?.sequence ?? 0) + 1,
          actor: 'CUSTOMER',
          channel: 'WEB',
          content: [{ schemaVersion: '1.0', blockType: 'TEXT', text }],
          cards: [],
          deliveryState: 'LOCAL_ONLY',
          processingState: 'NOT_STARTED',
          evidenceState: 'NOT_APPLICABLE',
          partial: false,
          clientMessageId: contribution.clientMessageId,
          acceptedAt: new Date(),
        },
      ])
    );
    if (!navigator.onLine) {
      setConnection('offline');
      return;
    }
    const page = await fetchTimeline({
      afterCursor: authoritativeCursor || undefined,
    }).catch(() => undefined);
    if (page) await reconcileContribution(contribution, page);
  }

  async function retry(message: ConversationMessageV1) {
    setError('');
    if (queued && queued.clientMessageId === message.messageId) {
      // Never reached the server: resend it under its own idempotency key.
      await submit(queued, authoritativeCursor);
      return;
    }
    // Another device has no local key; the server owns the original key and resolves it by message id.
    const idempotencyKey = localStorage.getItem(retryKey(relationshipId, message.messageId)) ?? crypto.randomUUID();
    try {
      await fetchTimeline({ afterCursor: authoritativeCursor || undefined });
      const response = await fetch(`/api/conversations/${encodeURIComponent(relationshipId)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'retry',
          messageId: message.messageId,
          idempotencyKey,
        }),
      });
      if (!response.ok) throw new Error(await readProblem(response));
      const submission = ConversationSubmissionV1FromJSON(await response.json());
      setMessages((current) => mergeMessages(current, [submission.message]));
      setExecutionId(submission.executionId);
      setAnnouncement('Retry accepted for the original message.');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Retry outcome is unknown.');
    }
  }

  async function recover(message: ConversationMessageV1) {
    if (recoveringMessageId || connection === 'stopped') return;
    setRecoveringMessageId(message.messageId);
    setError('');
    try {
      const status = await fetch(
        `/api/conversations/${encodeURIComponent(relationshipId)}?messageExecutionId=${encodeURIComponent(message.messageId)}`,
        { cache: 'no-store' }
      );
      if (!status.ok) throw new Error(await readProblem(status));
      const execution = ConversationExecutionStatusV1FromJSON(await status.json());
      if (!Number.isSafeInteger(execution.projectionVersion) || execution.projectionVersion === undefined)
        throw new Error('Recovery version is unavailable. Refresh before checking this result.');
      const response = await fetch(`/api/conversations/${encodeURIComponent(relationshipId)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'reconcile',
          executionId: execution.executionId,
          messageId: message.messageId,
          expectedProjectionVersion: execution.projectionVersion,
          idempotencyKey: crypto.randomUUID(),
        }),
      });
      if (!response.ok) throw new Error(await readProblem(response));
      const outcome = ConversationReconciliationOutcomeV1FromJSON(await response.json());
      await fetchTimeline();
      setAnnouncement(
        outcome.state === 'UNRESOLVED'
          ? 'The original runtime result is still unknown. Operator reconciliation is required. No work was restarted.'
          : 'The original runtime result was recovered. No work was restarted.'
      );
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Recovery outcome is unknown. No work was restarted.');
    } finally {
      setRecoveringMessageId(undefined);
    }
  }

  async function cancel() {
    if (!executionId) return;
    const key = cancellationKey(relationshipId, executionId);
    const idempotencyKey = localStorage.getItem(key) ?? crypto.randomUUID();
    localStorage.setItem(key, idempotencyKey);
    const response = await fetch(`/api/conversations/${encodeURIComponent(relationshipId)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'cancel', executionId, idempotencyKey }),
    });
    if (!response.ok) {
      setError(await readProblem(response));
      return;
    }
    setAnnouncement('Cancellation requested. Accepted partial content remains incomplete.');
    await fetchTimeline({
      afterCursor: authoritativeCursor || undefined,
    }).catch(() => undefined);
  }

  let previousDate = '';
  let previousChannel = '';
  const runs = workbench ? failedRuns(messages) : [];
  const foldOf = new Map<string, FailedRun>();
  for (const run of runs) for (const id of run.ids) foldOf.set(id, run);
  const compactSkill = workbench && conversationSkills.length === 1;
  const sendLabel = queued && connection === 'offline' ? 'Queued' : sending ? 'Sending' : 'Send';
  return (
    <section
      className="conversation-experience"
      aria-labelledby="conversation-title"
      data-variant={workbench ? 'workbench' : undefined}
    >
      <header className="conversation-heading">
        <div>
          {workbench ? <ExpertIdentity /> : <p className="section-label">Conversation</p>}
          <h2 id="conversation-title">{workbench && heading ? heading : 'Work with your professional'}</h2>
        </div>
        <span className={`connection-state connection-${connection}`}>
          {connection === 'offline' ? <WifiOff aria-hidden="true" size={16} /> : null}
          {connection.replaceAll('_', ' ')}
        </span>
        {workbench ? <CelebrationSwitch /> : null}
      </header>

      {nextCursor ? (
        <button className="load-older" onClick={() => void fetchTimeline({ cursor: nextCursor })} type="button">
          Load earlier messages
        </button>
      ) : null}
      <div className="conversation-timeline" aria-busy={loading} aria-label="Conversation timeline">
        {loading ? (
          <p className="conversation-empty">
            <LoaderCircle aria-hidden="true" className="spin" /> Loading conversation…
          </p>
        ) : null}
        {!loading && messages.length === 0 ? (
          <p className="conversation-empty">No messages yet. Start with a clear outcome for your professional.</p>
        ) : null}
        {messages.map((message) => {
          const date = message.acceptedAt.toLocaleDateString(locale, {
            day: 'numeric',
            month: 'long',
            year: 'numeric',
          });
          const showDate = date !== previousDate;
          const showChannel = message.channel !== previousChannel;
          previousDate = date;
          previousChannel = message.channel;
          const fold = foldOf.get(message.messageId);
          const foldRow =
            fold && fold.first === message.messageId ? (
              <output className="failed-fold">
                <span>{fill(copy.failedFold, { n: fold.customers })}</span>
                <span className="failed-fold-actions">
                  <button
                    aria-expanded={Boolean(openRuns[fold.key])}
                    className="retry-command"
                    onClick={() => setOpenRuns((current) => ({ ...current, [fold.key]: !current[fold.key] }))}
                    type="button"
                  >
                    {openRuns[fold.key] ? copy.failedHide : copy.failedShow}
                  </button>
                  <button
                    className="retry-command"
                    onClick={() => {
                      updateDraft(fold.lastCustomerText);
                      draftField.current?.focus();
                    }}
                    type="button"
                  >
                    {copy.failedAgain}
                  </button>
                </span>
              </output>
            ) : null;
          if (fold && !openRuns[fold.key]) return foldRow ? <div key={message.messageId}>{foldRow}</div> : null;
          return (
            <div key={message.messageId}>
              {foldRow}
              {showDate ? (
                <p className="conversation-separator">
                  <span>{date}</span>
                </p>
              ) : null}
              {showChannel ? <p className="channel-separator">{message.channel.toLowerCase()} channel</p> : null}
              {message.messageId === unreadBoundary ? <p className="unread-boundary">Unread messages</p> : null}
              <article
                aria-label={
                  message.actor === 'CUSTOMER'
                    ? 'Your message'
                    : message.actor === 'PROFESSIONAL'
                      ? 'Reply from your professional'
                      : 'Message from WAOOAW'
                }
                className={`conversation-message message-${message.actor.toLowerCase()}`}
              >
                {message.content.map((block, index) => (
                  <p key={`${message.messageId}-${index}`}>{block.text}</p>
                ))}
                {message.partial ? (
                  <p className="partial-disclosure">
                    Incomplete response · {message.completionReason?.replaceAll('_', ' ') ?? 'still changing'}
                  </p>
                ) : null}
                {message.cards.map((card) => (
                  <Card
                    canRetry={message.deliveryState === 'FAILED' || message.deliveryState === 'UNRESOLVED'}
                    card={card}
                    key={card.cardId}
                    onRetry={() => void retry(message)}
                  />
                ))}
                <MessageStatus message={message} />
                {message.actor === 'CUSTOMER' &&
                (['QUEUED', 'RUNNING', 'UNRESOLVED'].includes(message.processingState) ||
                  message.deliveryState === 'UNRESOLVED') ? (
                  <button
                    className="retry-command"
                    disabled={Boolean(recoveringMessageId) || connection === 'stopped'}
                    onClick={() => void recover(message)}
                    type="button"
                  >
                    Check original runtime result
                  </button>
                ) : null}
                {message.deliveryState === 'FAILED' || message.deliveryState === 'UNRESOLVED' ? (
                  <button className="retry-command" onClick={() => void retry(message)} type="button">
                    <RotateCcw aria-hidden="true" size={16} />
                    Retry original message
                  </button>
                ) : null}
              </article>
            </div>
          );
        })}
        {workbench ? <ConversationNotices /> : null}
      </div>

      <form
        className="conversation-composer"
        onSubmit={(event) => {
          event.preventDefault();
          void sendMessage();
        }}
      >
        {skillsLoaded && !conversationSkills.length ? (
          <output>
            {skillsUnavailableMessage(skillsReason ?? 'NO_ACCEPTED_SKILL')}
            {skillsReason ? <small> Reason: {skillsReason}</small> : null}
          </output>
        ) : (
          <>
            <label
              className={compactSkill ? 'visually-hidden' : undefined}
              htmlFor={`conversation-skill-${relationshipId}`}
            >
              Skill for this message
            </label>
            <select
              className={compactSkill ? 'visually-hidden' : undefined}
              disabled={connection === 'stopped' || sending || Boolean(queued) || !skillsLoaded}
              id={`conversation-skill-${relationshipId}`}
              onChange={(event) => setSelectedSkillId(event.target.value)}
              value={selectedSkillId}
            >
              {conversationSkills.length === 1 ? null : (
                <option value="">{skillsLoaded ? 'Choose a Skill for this message' : 'Loading Skills'}</option>
              )}
              {conversationSkills.map((skill) => (
                <option key={`${skill.skillId}:${skill.skillVersion}`} value={skill.skillId}>
                  {skill.skillId.replaceAll('_', ' ').toLowerCase()} · {skill.skillVersion}
                  {skill.basis === 'TRIAL_ADVISORY_DEFAULT' ? ' · advice only in your Trial' : ''}
                </option>
              ))}
            </select>
          </>
        )}
        {workbench && aboveComposer ? <div className="wb-above-composer">{aboveComposer}</div> : null}
        <label className={workbench ? 'visually-hidden' : undefined} htmlFor={`conversation-draft-${relationshipId}`}>
          Message your professional
        </label>
        <textarea
          disabled={connection === 'stopped'}
          id={`conversation-draft-${relationshipId}`}
          maxLength={32000}
          onChange={(event) => updateDraft(event.target.value)}
          onKeyDown={draftKeyDown}
          placeholder="Describe the outcome you need"
          ref={draftField}
          rows={workbench ? 1 : 3}
          value={draft}
        />
        <div className="composer-commands">
          <span
            className={voiceNote ? 'voice-note' : undefined}
            data-kind={voiceNote?.kind}
            role={voiceNote ? (voiceNote.kind === 'error' ? 'alert' : 'status') : undefined}
          >
            {voiceNote
              ? voiceNote.text
              : connection === 'offline' || queued
                ? 'Draft retained on this device until reconciliation.'
                : workbench
                  ? 'Enter sends · Alt+Enter new line'
                  : 'Enter sends only with the Send button.'}
          </span>
          {executionId ? (
            <button className="cancel-command" onClick={() => void cancel()} type="button">
              <Square aria-hidden="true" size={16} />
              Cancel response
            </button>
          ) : null}
          <VoiceMic
            locale={voiceLanguage}
            onNote={setVoiceNote}
            onText={(text) => {
              updateDraft(draft.trim() ? `${draft.trimEnd()} ${text}` : text);
              draftField.current?.focus();
            }}
            relationshipId={relationshipId}
            relationshipStopped={connection === 'stopped'}
          />
          <button
            aria-label={workbench ? sendLabel : undefined}
            className="send-command"
            disabled={!draft.trim() || !selectedSkillId || sending || Boolean(queued) || connection === 'stopped'}
            type="submit"
          >
            {sending ? (
              <LoaderCircle aria-hidden="true" className="spin" size={18} />
            ) : workbench ? (
              <ArrowUp aria-hidden="true" size={20} />
            ) : (
              <Send aria-hidden="true" size={18} />
            )}
            {workbench ? null : sendLabel}
          </button>
        </div>
      </form>
      {error ? (
        <p className="conversation-error" role="alert">
          {error}
          {error === SKILL_REQUIRED_TITLE ? (
            <>
              {' '}
              <a href={`/relationships/${encodeURIComponent(relationshipId)}#skill-decisions-title`}>
                Choose skills for this agent
              </a>
            </>
          ) : null}
        </p>
      ) : null}
      <output className="visually-hidden" aria-live="polite" aria-atomic="true">
        {announcement}
      </output>
    </section>
  );
}
