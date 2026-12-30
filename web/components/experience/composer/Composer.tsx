'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05, S06 (D12, COMP-01..15, P05-A03, P05-A04, ADD-10, ADD-37)
// Constitutional basis: C-001, C-049, C-059, C-063

import { ArrowUp, LoaderCircle, Mic, Paperclip, Square, X } from 'lucide-react';
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react';
import { handleComposerKey, isComposing } from '@/components/conversation/composer-keys';
import { VoiceMic, voiceLocale, type VoiceNote } from '@/components/conversation/VoiceMic';
import { conversationActivityEvent } from '@/lib/conversation-events';
import { conversationDraftKey, draftCarriedEvent } from '@/lib/experience/induction/draft-carry';
import { composerCopyFor, type ComposerCopy } from '@/lib/experience/composer/composer-copy';
import {
  appendHistory,
  cancelOperation,
  evaluateAttachment,
  isOpenOperation,
  newAttempt,
  noticeFor,
  operationLine,
  readHistory,
  sendIntent,
  stepHistory,
  uploadNotice,
  type Attempt,
  type ContextSource,
  type Notice,
  type PointedSubject,
  type ProcessingState,
  type UploadResult,
} from '@/lib/experience/composer/composer-logic';

export type ComposerProps = {
  relationshipId: string;
  contextSource: ContextSource;
  /** The outcome or subject the customer pointed at, with its version; absent means the relationship itself. */
  subject?: PointedSubject | null;
  onClearSubject?: () => void;
  locale?: string;
  /** The language voice is offered in; English, Hindi and Marathi only (existing reviewed voice route). */
  voiceLanguage?: string;
  voiceAdmitted?: boolean;
  stopped?: boolean;
  /** The canonical processing state of the latest contribution, from the timeline or stream; never guessed here. */
  processingState?: ProcessingState;
  /** File types the server admits. Empty (the default) means attachments are not accepted and nothing is ingested. */
  admittedAttachmentTypes?: readonly string[];
  uploader?: (file: File) => Promise<UploadResult>;
  onSubmitted?: (accepted: { operationId: string; clientMessageId: string; text: string }) => void;
  copy?: ComposerCopy;
};

const draftKey = conversationDraftKey;

function readDraft(relationshipId: string): string {
  try {
    return localStorage.getItem(draftKey(relationshipId)) ?? '';
  } catch {
    return '';
  }
}

export function Composer({
  relationshipId,
  contextSource,
  subject,
  onClearSubject,
  locale = 'en',
  voiceLanguage = 'en-IN',
  voiceAdmitted = true,
  stopped = false,
  processingState,
  admittedAttachmentTypes = [],
  uploader,
  onSubmitted,
  copy = composerCopyFor(locale),
}: ComposerProps) {
  const [draft, setDraft] = useState(() => readDraft(relationshipId));
  const [sending, setSending] = useState(false);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [voiceNote, setVoiceNote] = useState<VoiceNote>(null);
  const [operationId, setOperationId] = useState<string>();
  const [activity, setActivity] = useState(false);
  const [cancelNote, setCancelNote] = useState('');
  const [micNote, setMicNote] = useState('');
  const field = useRef<HTMLTextAreaElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const attempt = useRef<Attempt | null>(null);
  const contextVersion = useRef<string>();
  const locked = useRef(false);
  const history = useRef<string[]>([]);
  const cursor = useRef(0);
  const id = `composer-${relationshipId}`;

  useEffect(() => {
    history.current = readHistory(localStorage, relationshipId);
    setDraft(readDraft(relationshipId));
  }, [relationshipId]);

  useEffect(() => {
    const onCarried = (event: Event) => {
      if ((event as CustomEvent<string>).detail === relationshipId)
        setDraft((current) => current || readDraft(relationshipId));
    };
    window.addEventListener(draftCarriedEvent, onCarried);
    return () => window.removeEventListener(draftCarriedEvent, onCarried);
  }, [relationshipId]);

  useEffect(() => {
    const onActivity = (event: Event) => {
      if ((event as CustomEvent<string>).detail === 'done') setActivity(true);
    };
    window.addEventListener(conversationActivityEvent, onActivity);
    return () => window.removeEventListener(conversationActivityEvent, onActivity);
  }, []);

  function updateDraft(value: string) {
    setDraft(value);
    try {
      if (value) localStorage.setItem(draftKey(relationshipId), value);
      else localStorage.removeItem(draftKey(relationshipId));
    } catch {
      // The draft stays in the box even when this device will not store it.
    }
  }

  async function send() {
    const text = draft.trim();
    if (!text || locked.current || stopped) return;
    locked.current = true;
    setSending(true);
    setNotice(null);
    setCancelNote('');
    // The same unchanged text is the same attempt, so a retry is replayed by the server and never runs twice.
    if (!attempt.current || attempt.current.text !== text) attempt.current = newAttempt(text);
    const current = attempt.current;
    try {
      const outcome = await sendIntent({
        relationshipId,
        attempt: current,
        contextSource,
        contextVersion: contextVersion.current,
        subject: subject ?? undefined,
        locale,
      });
      if (outcome.kind === 'ACCEPTED') {
        contextVersion.current = outcome.contextVersion;
        attempt.current = null;
        cursor.current = 0;
        history.current = appendHistory(localStorage, relationshipId, text);
        updateDraft('');
        setActivity(false);
        setOperationId(outcome.operationId);
        onSubmitted?.({ operationId: outcome.operationId, clientMessageId: current.clientMessageId, text });
      } else {
        // The draft is kept on every refusal; a stale context is dropped so the next try reads the current one.
        if (outcome.kind === 'FAILED' && outcome.reason === 'CONTEXT') contextVersion.current = undefined;
        setNotice(noticeFor(outcome, copy));
      }
    } finally {
      locked.current = false;
      setSending(false);
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void send();
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    const recalling = !draft.trim() || cursor.current > 0;
    if ((event.key === 'ArrowUp' || event.key === 'ArrowDown') && recalling && !isComposing(event)) {
      const step = stepHistory(history.current, cursor.current, event.key === 'ArrowUp' ? 'previous' : 'next');
      if (event.key === 'ArrowUp' && step.cursor === cursor.current) return;
      event.preventDefault();
      cursor.current = step.cursor;
      updateDraft(step.text);
      return;
    }
    handleComposerKey(event, { value: draft, setValue: updateDraft, send: () => void send() });
  }

  async function onFile(file: File | undefined) {
    if (!file) return;
    const verdict = evaluateAttachment(file, admittedAttachmentTypes);
    if (!verdict.ok || !uploader) {
      setNotice({
        tone: 'info',
        text: verdict.ok || verdict.reason === 'NONE_ADMITTED' ? copy.attachNone : copy.attachUnsupported,
      });
      return;
    }
    setNotice({ tone: 'info', text: copy.attachChecking });
    setNotice(uploadNotice(await uploader(file).catch((): UploadResult => 'FAILED'), copy));
  }

  const open = operationId !== undefined && isOpenOperation(processingState);
  const status = operationId
    ? processingState === undefined && activity
      ? copy.updated
      : operationLine(processingState, copy)
    : '';
  const attachmentsOffered = admittedAttachmentTypes.length > 0 && Boolean(uploader);
  const micLanguage = voiceLocale(voiceLanguage);

  return (
    <form aria-label={copy.region} className="conversation-composer" onSubmit={onSubmit}>
      {subject ? (
        <span className="composer-chip">
          {copy.pointing}: {subject.label ?? subject.subjectId}
          {onClearSubject ? (
            <button aria-label={copy.clearPointing} onClick={onClearSubject} type="button">
              <X aria-hidden="true" size={14} />
            </button>
          ) : null}
        </span>
      ) : null}
      <label className="visually-hidden" htmlFor={id}>
        {copy.label}
      </label>
      <textarea
        aria-describedby={`${id}-hint`}
        id={id}
        maxLength={32000}
        onChange={(event) => {
          cursor.current = 0;
          updateDraft(event.target.value);
        }}
        onKeyDown={onKeyDown}
        placeholder={copy.placeholder}
        ref={field}
        rows={1}
        value={draft}
      />
      <div className="composer-commands">
        <span id={`${id}-hint`}>
          {copy.hint} {copy.historyHint}
        </span>
        {open ? (
          <button
            className="cancel-command"
            onClick={() =>
              void cancelOperation(relationshipId, operationId).then((ok) =>
                setCancelNote(ok ? copy.cancelRequested : copy.cancelFailed)
              )
            }
            type="button"
          >
            <Square aria-hidden="true" size={16} />
            {copy.cancel}
          </button>
        ) : null}
        <button
          aria-label={copy.attach}
          className="mic-command"
          onClick={() =>
            attachmentsOffered ? picker.current?.click() : setNotice({ tone: 'info', text: copy.attachNone })
          }
          title={copy.attach}
          type="button"
        >
          <Paperclip aria-hidden="true" size={20} />
        </button>
        {attachmentsOffered ? (
          <input
            accept={admittedAttachmentTypes.join(',')}
            aria-label={copy.attach}
            hidden
            onChange={(event) => {
              void onFile(event.target.files?.[0]);
              event.target.value = '';
            }}
            ref={picker}
            type="file"
          />
        ) : null}
        {micLanguage && voiceAdmitted ? (
          <VoiceMic
            locale={voiceLanguage}
            onNote={setVoiceNote}
            onText={(text) => {
              updateDraft(draft.trim() ? `${draft.trimEnd()} ${text}` : text);
              field.current?.focus();
            }}
            relationshipId={relationshipId}
            relationshipStopped={stopped}
          />
        ) : (
          <button
            aria-label={copy.mic}
            className="mic-command"
            onClick={() => setMicNote(micLanguage ? copy.micNotAdmitted : copy.micUnavailable)}
            title={copy.mic}
            type="button"
          >
            <Mic aria-hidden="true" size={20} />
          </button>
        )}
        <button
          aria-label={copy.send}
          className="send-command"
          disabled={!draft.trim() || sending || stopped}
          type="submit"
        >
          {sending ? (
            <LoaderCircle aria-hidden="true" className="spin" size={18} />
          ) : (
            <ArrowUp aria-hidden="true" size={20} />
          )}
        </button>
      </div>
      {voiceNote ? (
        <p data-kind={voiceNote.kind} role={voiceNote.kind === 'error' ? 'alert' : 'status'}>
          {voiceNote.text}
        </p>
      ) : null}
      {micNote ? <output>{micNote}</output> : null}
      {notice ? (
        <p className="composer-notice" data-kind={notice.tone} role={notice.tone === 'error' ? 'alert' : 'status'}>
          {notice.text}
          {notice.tone === 'error' && draft ? ` ${copy.draftKept}` : ''}
          {notice.retry ? (
            <>
              {' '}
              <button disabled={sending || stopped} onClick={() => void send()} type="button">
                {copy.retry}
              </button>
              <small> {copy.retryNote}</small>
            </>
          ) : null}
        </p>
      ) : null}
      <output aria-atomic="true" aria-live="polite" className="composer-operation">
        {status}
        {cancelNote ? ` ${cancelNote}` : ''}
      </output>
    </form>
  );
}
