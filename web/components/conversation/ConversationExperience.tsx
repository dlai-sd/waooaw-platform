'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003, WC205-R011
// Implements: architecture/reference/ux/wc-034-implementation-decomposition.md §F3 Conversation Core
// Constitutional basis: C-001 (Human Override), C-023 (Evidence First), C-059 (Implementation Traceability), C-063 (Data Minimisation)
// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R005
// Constitutional basis: C-059, C-063, C-101

import {
  ArrowUp,
  Ban,
  Check,
  CircleAlert,
  CircleCheck,
  Clock3,
  LoaderCircle,
  Pin,
  PinOff,
  RotateCcw,
  SlidersHorizontal,
  Square,
  WifiOff,
  X,
} from 'lucide-react';
import { useCallback, useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import type { ConversationMessageV1 } from '@/lib/api/generated/models/ConversationMessageV1';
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
  isPointPinned,
  type OutputPoint,
  publishConversationActivity,
  publishOutputDeclared,
  publishOwnerMessage,
  setPointPinned,
  setPointTarget,
  subscribePointTarget,
  subscribeTurnRequest,
} from '@/lib/conversation-events';
import { type ConversationProblem, readConversationProblem, REQUEST_REFUSED_CODE } from '@/lib/conversation/problem';
import { fill, useExperienceCopy } from '@/lib/workbench/experience-copy';
import { handleComposerKey } from './composer-keys';
import { composerCopy } from '@/lib/experience/composer/composer-copy';
import { retirementActive } from '@/lib/experience/retirement';
import { useExperienceFlags } from '@/components/experience/ExperienceFlagsProvider';
import { newAttempt, noticeFor, sendIntent } from '@/lib/experience/composer/composer-logic';
import { conversationCopy, fillCopy, restartText, unavailableText } from './conversation-copy';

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

// WC232-R005: runtime switch (WC232_INTENT_FIRST_ENABLED), default off. On, the composer sends intent-first through the channel-neutral route.
// WC232-R016: it is also the route once the legacy skill selector is retired (parity PASS with evidence, and its switch on).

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

// The tile the customer pointed at. The board may add the tile's state (SEEN: the agent found a value and awaits the customer).
type PointedTile = OutputPoint & { state?: string };

const isSeen = (tile: PointedTile | null) => tile?.state?.toUpperCase() === 'SEEN';

interface ConversationExperienceProps {
  relationshipId: string;
  locale?: string;
  /** The language the customer works in; decides whether the mic is offered (English, Hindi and Marathi only). */
  voiceLocale?: string;
  relationshipStopped?: boolean;
  /** Who can restart stopped work, when the page knows it; otherwise the composer says "contact support". */
  restartBy?: 'owner' | 'support';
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
  return (await readConversationProblem(response)).title;
}

const SKILL_REQUIRED_TITLE = 'Enable a skill first.';
const POINT_TAG_LIMIT = 60;

function pointTagsKey(relationshipId: string) {
  return `waooaw:conversation:${relationshipId}:pointing-tags`;
}

function textOf(message: ConversationMessageV1) {
  return message.content.map((block) => block.text).join('\n');
}

// A send or a retry the platform answered with a problem; the problem says whether trying again can help.
class SendRefused extends Error {
  constructor(readonly problem: ConversationProblem) {
    super(problem.title);
  }

  get status() {
    return this.problem.status;
  }

  // A refusal, or a 4xx other than timeout or rate limit, is definite: the message was not accepted.
  get definite() {
    return (
      this.problem.code === REQUEST_REFUSED_CODE ||
      (this.problem.status >= 400 &&
        this.problem.status < 500 &&
        this.problem.status !== 408 &&
        this.problem.status !== 429)
    );
  }
}

// What the banner knows about the last problem beyond its title: the reference, the wait, and the text to edit.
interface ErrorMeta {
  title: string;
  correlationId?: string;
  retryAfterSeconds?: number;
  editText?: string;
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

// WC223-R005: a customer never reads an audit word. The audit status (delivery, processing, evidence) is kept for the failed
// message alone, inside a collapsed "Details" disclosure; Founder and audit surfaces read it from the record.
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

// A send the customer can still recover: it never arrived, its outcome is unknown, or the platform refused it as written.
function failedSend(message: ConversationMessageV1, blocked: Record<string, string>) {
  return (
    message.deliveryState === 'FAILED' ||
    message.deliveryState === 'UNRESOLVED' ||
    blocked[message.messageId] !== undefined
  );
}

// The time of the message and, for the customer's own, the sent mark. Nothing else is said under a message.
function MessageFooter({
  message,
  locale,
  words,
}: {
  message: ConversationMessageV1;
  locale: string;
  words: ReturnType<typeof conversationCopy>;
}) {
  return (
    <div className="message-status message-meta">
      <time dateTime={message.acceptedAt.toISOString()}>
        {message.acceptedAt.toLocaleTimeString(locale, { hour: 'numeric', minute: '2-digit' })}
      </time>
      {message.actor === 'CUSTOMER' ? <SentMark message={message} words={words} /> : null}
    </div>
  );
}

// The only mark a customer message carries: sent, waiting to be sent, or not sent. Its name is the accessible name.
function SentMark({ message, words }: { message: ConversationMessageV1; words: ReturnType<typeof conversationCopy> }) {
  const mark =
    message.deliveryState === 'ACCEPTED'
      ? { icon: Check, label: words.markSent, state: 'sent' }
      : message.deliveryState === 'LOCAL_ONLY'
        ? { icon: Clock3, label: words.markWaiting, state: 'waiting' }
        : { icon: CircleAlert, label: words.markFailed, state: 'failed' };
  const Icon = mark.icon;
  return (
    <span aria-label={mark.label} className="message-mark" data-state={mark.state} role="img">
      <Icon aria-hidden="true" size={14} />
    </span>
  );
}

export function ConversationExperience({
  relationshipId,
  locale = 'en-IN',
  voiceLocale: voiceLanguage = 'en-IN',
  relationshipStopped = false,
  restartBy,
  variant,
  heading,
  aboveComposer,
}: ConversationExperienceProps) {
  const flags = useExperienceFlags();
  const INTENT_FIRST =
    flags.intentFirst ||
    retirementActive('LEGACY_SKILL_SELECTOR', undefined, { LEGACY_SKILL_SELECTOR: flags.retireSkillSelector });
  const workbench = variant === 'workbench';
  const copy = useExperienceCopy();
  const words = conversationCopy(voiceLanguage);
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
  const [error, setError] = useState('');
  const [errorMeta, setErrorMeta] = useState<ErrorMeta>();
  const [announcement, setAnnouncement] = useState('');
  const [pointed, setPointed] = useState<PointedTile | null>(null);
  const [pinned, setPinned] = useState(false);
  const [pointTags, setPointTags] = useState<Record<string, string>>({});
  const [menuOpen, setMenuOpen] = useState(false);
  // Messages whose original cannot be retried (the platform refused it, or it never arrived): the customer edits and sends again.
  const [blocked, setBlocked] = useState<Record<string, string>>({});
  const draftField = useRef<HTMLTextAreaElement>(null);
  const timelineRef = useRef<HTMLDivElement>(null);
  const stopped = relationshipStopped || connection === 'stopped';

  // WC220-R013 and WC221 J-02: the tile the customer chose on the board shows as a chip in the box.
  useEffect(() => {
    setPointed(currentPointTarget());
    setPinned(isPointPinned());
    return subscribePointTarget((change) => {
      setPointed(change.target);
      setPinned(change.pinned === true);
    });
  }, []);

  // WC221 J-03: the label a message was sent with stays for the session, so the message keeps its "Pointing at" tag.
  useEffect(() => {
    try {
      setPointTags(JSON.parse(sessionStorage.getItem(pointTagsKey(relationshipId)) ?? '{}') as Record<string, string>);
    } catch {
      setPointTags({});
    }
  }, [relationshipId]);

  function rememberPointTag(clientMessageId: string, label: string) {
    setPointTags((current) => {
      const next = Object.fromEntries(Object.entries({ ...current, [clientMessageId]: label }).slice(-POINT_TAG_LIMIT));
      try {
        sessionStorage.setItem(pointTagsKey(relationshipId), JSON.stringify(next));
      } catch {
        // The tag is a convenience; a full or blocked store only means it is not kept for a reload.
      }
      return next;
    });
  }

  const showProblem = useCallback((problem: ConversationProblem, editText?: string) => {
    setError(problem.title);
    setErrorMeta({
      title: problem.title,
      correlationId: problem.correlationId,
      retryAfterSeconds: problem.retryable ? problem.retryAfterSeconds : undefined,
      editText: problem.retryable ? undefined : editText,
    });
  }, []);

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
    if (!field) return;
    field.style.blockSize = 'auto';
    field.style.blockSize = `${field.scrollHeight}px`;
  }, [draft]);

  // The message list is the one scroll area of the pane; it opens at the newest message and follows a new one.
  const newestMessageId = messages.at(-1)?.messageId;
  // biome-ignore lint/correctness/useExhaustiveDependencies: the list scrolls when the newest message changes
  useEffect(() => {
    const list = timelineRef.current;
    if (list) list.scrollTop = list.scrollHeight;
  }, [newestMessageId, loading]);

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
    const onStopped = (event: Event) => {
      if ((event as CustomEvent<{ relationshipId?: string }>).detail?.relationshipId !== relationshipId) return;
      setConnection('stopped');
      setAnnouncement('Emergency Stop confirmed. Conversation commands are disabled.');
    };
    window.addEventListener('waooaw:relationship-stopped', onStopped);
    return () => window.removeEventListener('waooaw:relationship-stopped', onStopped);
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
        if (!response.ok) throw new SendRefused(await readConversationProblem(response));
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
        // C-05: a send that was accepted ends the failure the customer was shown for an earlier one.
        setError('');
        publishConversationActivity('sent');
        publishOwnerMessage(contribution.text);
        setAnnouncement('Message accepted. Professional processing is pending.');
      } catch (caught) {
        if (caught instanceof SendRefused) showProblem(caught.problem, contribution.text);
        else setError(caught instanceof Error ? caught.message : 'The send outcome is unknown.');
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
    [fetchTimeline, locale, relationshipId, showProblem]
  );

  const reconcileContribution = useCallback(
    async (contribution: QueuedContribution, page: ConversationTimelinePageV1) => {
      const canonical = page.items.find((item) => item.clientMessageId === contribution.clientMessageId);
      if (canonical) {
        localStorage.removeItem(storageKey(relationshipId, 'outbox'));
        localStorage.removeItem(storageKey(relationshipId, 'draft'));
        setQueued(undefined);
        setDraft('');
        setError('');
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
    handleComposerKey(event, {
      value: draft,
      setValue: updateDraft,
      send: () => {
        if (!stopped) void sendMessage();
      },
    });
  }

  // Escape lets go of the pointed tile (or closes the options menu first); the dock must not also close on that key.
  function composerKeyDown(event: KeyboardEvent<HTMLFormElement>) {
    if (event.key !== 'Escape') return;
    if (menuOpen) {
      event.stopPropagation();
      setMenuOpen(false);
    } else if (pointed) {
      event.stopPropagation();
      setPointTarget(null, 'cleared');
    }
  }

  // The customer's own words go back into the box, so a message that cannot be retried can be changed and sent again.
  function editAgain(text: string) {
    updateDraft(text);
    setError('');
    setErrorMeta(undefined);
    window.setTimeout(() => draftField.current?.focus(), 0);
  }

  async function sendIntentFirst(text: string, pointTarget?: { outputId: string; targetId: string; label?: string }) {
    setError('');
    setSending(true);
    // The pointed tile travels as a versioned subject (tile id + the declaration that showed it); never a skill.
    const point = pointTarget ?? currentPointTarget();
    const outcome = await sendIntent({
      relationshipId,
      attempt: newAttempt(text),
      locale,
      ...(point
        ? {
            subject: {
              subjectId: point.targetId,
              subjectVersion: point.outputId,
              contextKey: 'INDUCTION',
              label: point.label,
            },
          }
        : {}),
      contextSource: async () => {
        const response = await fetch(`/api/conversations/${encodeURIComponent(relationshipId)}/context-version`, {
          cache: 'no-store',
        });
        return response.ok ? ((await response.json()) as { contextVersion: string }) : null;
      },
    }).catch(() => null);
    setSending(false);
    if (outcome?.kind === 'ACCEPTED') {
      localStorage.removeItem(storageKey(relationshipId, 'draft'));
      setDraft('');
      // Released only on an accepted send; a pin keeps it (setPointTarget refuses to release a pinned point).
      if (point) setPointTarget(null, 'sent');
      publishConversationActivity('sent');
      await fetchTimeline({ afterCursor: authoritativeCursor || undefined }).catch(() => undefined);
      return;
    }
    // The draft stays in the box on every refusal; one plain sentence says what to do, never a skill menu.
    setError((outcome ? noticeFor(outcome, composerCopy)?.text : null) ?? composerCopy.unavailable);
  }

  async function sendMessage(request?: {
    text: string;
    pointTarget?: { outputId: string; targetId: string; label?: string };
  }) {
    const text = (request?.text ?? draft).trim();
    if (!text || sending || queued) return;
    // WC232-R005: with the experience on, the message goes through the channel-neutral route; the server resolves the skill and the
    // customer never names one. Off (the default), the delivered skill-named path below is unchanged and stays the safety path.
    if (INTENT_FIRST) {
      await sendIntentFirst(text, request?.pointTarget);
      return;
    }
    if (!selectedSkillId) {
      if (conversationSkills.length > 1) setMenuOpen(true);
      return;
    }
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
    setMenuOpen(false);
    if (point?.label) rememberPointTag(contribution.clientMessageId, point.label);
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
      if (!response.ok) throw new SendRefused(await readConversationProblem(response));
      const submission = ConversationSubmissionV1FromJSON(await response.json());
      setMessages((current) => mergeMessages(current, [submission.message]));
      setExecutionId(submission.executionId);
      setError('');
      setAnnouncement('Retry accepted for the original message.');
    } catch (caught) {
      if (caught instanceof SendRefused) {
        const text = textOf(message);
        showProblem(caught.problem, text);
        if (!caught.problem.retryable) setBlocked((current) => ({ ...current, [message.messageId]: text }));
      } else setError(caught instanceof Error ? caught.message : 'Retry outcome is unknown.');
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
  const compactSkill = conversationSkills.length === 1;
  const manySkills = conversationSkills.length > 1;
  const noSkills = skillsLoaded && !conversationSkills.length;
  const stoppedView = stopped || (noSkills && /STOP/i.test(skillsReason ?? ''));
  const needsChoice = !INTENT_FIRST && skillsLoaded && manySkills && !selectedSkillId;
  const sendLabel = queued && connection === 'offline' ? 'Queued' : sending ? 'Sending' : 'Send';
  const skillControlId = `conversation-skill-${relationshipId}`;
  const placeholder = pointed
    ? fillCopy(words.pointingPlaceholder, { label: pointed.label })
    : 'Describe the outcome you need';
  const skillLabel = (
    <label className={compactSkill ? 'visually-hidden' : undefined} htmlFor={skillControlId}>
      Skill for this message
    </label>
  );
  const skillSelect = (
    <select
      className={compactSkill ? 'visually-hidden' : undefined}
      disabled={stopped || sending || Boolean(queued) || !skillsLoaded}
      id={skillControlId}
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
  );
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
      <div
        className="conversation-timeline"
        aria-busy={loading}
        aria-label="Conversation timeline"
        ref={timelineRef}
        // biome-ignore lint/a11y/noNoninteractiveTabindex: a scrolling region must be reachable by keyboard (WCAG 2.1.1)
        tabIndex={0}
      >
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
                {pointTags[message.clientMessageId ?? message.messageId] ? (
                  <span className="message-pointing">
                    {fillCopy(words.pointingTag, { label: pointTags[message.clientMessageId ?? message.messageId] })}
                  </span>
                ) : null}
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
                <MessageFooter locale={locale} message={message} words={words} />
                {failedSend(message, blocked) ? (
                  <div className="message-failed">
                    <p>{blocked[message.messageId] !== undefined ? words.sendRefused : words.sendFailed}</p>
                    {blocked[message.messageId] !== undefined ? (
                      <button
                        className="retry-command"
                        onClick={() => editAgain(blocked[message.messageId])}
                        type="button"
                      >
                        {words.editAndSend}
                      </button>
                    ) : (
                      <button className="retry-command" onClick={() => void retry(message)} type="button">
                        <RotateCcw aria-hidden="true" size={16} />
                        {words.tryAgain}
                      </button>
                    )}
                    <details className="message-details">
                      <summary>{words.details}</summary>
                      <MessageStatus message={message} />
                    </details>
                  </div>
                ) : null}
              </article>
            </div>
          );
        })}
        {workbench ? <ConversationNotices /> : null}
      </div>

      {error ? (
        <p className="conversation-error" role="alert">
          {error}
          {errorMeta?.title === error && errorMeta.retryAfterSeconds ? (
            <> {fillCopy(words.retryIn, { n: errorMeta.retryAfterSeconds })}</>
          ) : null}
          {errorMeta?.title === error && errorMeta.correlationId ? (
            <> {fillCopy(words.reference, { id: errorMeta.correlationId })}</>
          ) : null}
          {error === SKILL_REQUIRED_TITLE ? (
            <>
              {' '}
              <a href={`/relationships/${encodeURIComponent(relationshipId)}#skill-decisions-title`}>
                Choose skills for this agent
              </a>
            </>
          ) : null}
          {errorMeta?.title === error && errorMeta.editText !== undefined ? (
            <>
              {' '}
              <button
                className="conversation-error-action"
                onClick={() => editAgain(errorMeta.editText ?? '')}
                type="button"
              >
                {words.editAndSend}
              </button>
            </>
          ) : null}
        </p>
      ) : null}

      <form
        className="conversation-composer"
        onKeyDown={composerKeyDown}
        onSubmit={(event) => {
          event.preventDefault();
          void sendMessage();
        }}
      >
        {stoppedView ? (
          <output className="composer-notice" data-kind="stopped">
            <span>{words.stopped}</span> <small>{restartText(words, restartBy)}</small>
          </output>
        ) : noSkills ? (
          <output className="composer-notice">{unavailableText(words, skillsReason)}</output>
        ) : compactSkill ? (
          <>
            {skillLabel}
            {skillSelect}
          </>
        ) : null}
        {workbench && aboveComposer ? <div className="wb-above-composer">{aboveComposer}</div> : null}
        {pointed ? (
          <div className="composer-chips">
            <span className="composer-chip" data-state={pointed.state}>
              <span className="composer-chip-label">{pointed.label}</span>
              <button
                aria-label={fillCopy(words.pinPointing, { label: pointed.label })}
                aria-pressed={pinned}
                className="composer-chip-remove"
                onClick={() => setPointPinned(!pinned)}
                type="button"
              >
                {pinned ? <PinOff aria-hidden="true" size={14} /> : <Pin aria-hidden="true" size={14} />}
              </button>
              <button
                aria-label={fillCopy(words.stopPointing, { label: pointed.label })}
                className="composer-chip-remove"
                onClick={() => setPointTarget(null, 'cleared')}
                type="button"
              >
                <X aria-hidden="true" size={14} />
              </button>
            </span>
          </div>
        ) : null}
        {pointed && isSeen(pointed) && !stopped ? (
          <fieldset className="composer-quick">
            <legend className="visually-hidden">{words.quickLabel}</legend>
            {[words.quickYes, words.quickNo].map((answer) => (
              <button
                disabled={sending || Boolean(queued) || (!INTENT_FIRST && !selectedSkillId)}
                key={answer}
                onClick={() =>
                  void sendMessage({
                    text: answer,
                    pointTarget: { outputId: pointed.outputId, targetId: pointed.targetId, label: pointed.label },
                  })
                }
                type="button"
              >
                {answer}
              </button>
            ))}
          </fieldset>
        ) : null}
        <label className="visually-hidden" htmlFor={`conversation-draft-${relationshipId}`}>
          Message your professional
        </label>
        <textarea
          disabled={stopped}
          id={`conversation-draft-${relationshipId}`}
          maxLength={32000}
          onChange={(event) => updateDraft(event.target.value)}
          onKeyDown={draftKeyDown}
          placeholder={placeholder}
          ref={draftField}
          rows={1}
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
                : needsChoice
                  ? words.chooseSkillHint
                  : words.enterHint}
          </span>
          {executionId ? (
            <button className="cancel-command" onClick={() => void cancel()} type="button">
              <Square aria-hidden="true" size={16} />
              Cancel response
            </button>
          ) : null}
          {manySkills && !INTENT_FIRST && !stoppedView ? (
            <div className="composer-skill" data-open={menuOpen}>
              <button
                aria-controls={`${skillControlId}-menu`}
                aria-expanded={menuOpen}
                aria-label={words.optionsLabel}
                className="composer-skill-button"
                data-needs-choice={needsChoice}
                onClick={() => setMenuOpen((open) => !open)}
                title={words.optionsLabel}
                type="button"
              >
                <SlidersHorizontal aria-hidden="true" size={18} />
              </button>
              <div className="composer-skill-menu" id={`${skillControlId}-menu`}>
                {skillLabel}
                {skillSelect}
              </div>
            </div>
          ) : null}
          <VoiceMic
            locale={voiceLanguage}
            onNote={setVoiceNote}
            onText={(text) => {
              updateDraft(draft.trim() ? `${draft.trimEnd()} ${text}` : text);
              draftField.current?.focus();
            }}
            relationshipId={relationshipId}
            relationshipStopped={stopped}
          />
          <button
            aria-label={sendLabel}
            className="send-command"
            disabled={!draft.trim() || (!INTENT_FIRST && !selectedSkillId) || sending || Boolean(queued) || stopped}
            type="submit"
          >
            {sending ? (
              <LoaderCircle aria-hidden="true" className="spin" size={18} />
            ) : (
              <ArrowUp aria-hidden="true" size={20} />
            )}
          </button>
        </div>
      </form>
      <output className="visually-hidden" aria-live="polite" aria-atomic="true">
        {announcement}
      </output>
    </section>
  );
}
