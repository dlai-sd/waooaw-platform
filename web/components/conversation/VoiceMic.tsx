'use client';

// Implements: WC-062 (voice product contract, dictation mode per Founder direction 2026-12-04); UX-VOICE-01, UX-VOICE-03, UX-VOICE-12
// Constitutional basis: C-001, C-023, C-049, C-059, C-063

import { LoaderCircle, Mic, Square, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { VoiceTranscriptV1FromJSON } from '@/lib/api/generated/models/VoiceTranscriptV1';

export type VoiceNote = { kind: 'info' | 'error'; text: string } | null;

type Capture = 'idle' | 'recording' | 'working';

const MAX_SECONDS = 180;

// Transcription is supported for English, Hindi and Marathi only; any other language keeps the complete text composer
// and never shows a mic, so a transcript is never fabricated for it.
export function voiceLocale(locale: string): string | null {
  const language = locale.toLowerCase().split('-')[0];
  return language === 'en' ? 'en-IN' : language === 'hi' ? 'hi-IN' : language === 'mr' ? 'mr-IN' : null;
}

async function problemTitle(response: Response) {
  const problem = (await response.json().catch(() => undefined)) as { title?: unknown } | undefined;
  return typeof problem?.title === 'string' ? problem.title : 'Voice is unavailable. You can type your message.';
}

function formatDuration(seconds: number) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

function supportedMimeType() {
  return ['audio/webm', 'audio/ogg'].find((type) => MediaRecorder.isTypeSupported(type)) ?? '';
}

type Props = {
  relationshipId: string;
  relationshipStopped: boolean;
  locale: string;
  /** The words the customer spoke; placed in the text box to edit and send with the normal send arrow. */
  onText: (text: string) => void;
  onNote: (note: VoiceNote) => void;
};

// A mic beside the send arrow. Press it, speak, press stop: the words appear in the text box. Nothing is sent until the
// customer presses the send arrow, and the recording is discarded as soon as it has been turned into text.
export function VoiceMic({ relationshipId, relationshipStopped, locale, onText, onNote }: Props) {
  const [state, setState] = useState<Capture>('idle');
  const [elapsed, setElapsed] = useState(0);
  const recorder = useRef<MediaRecorder>();
  const stream = useRef<MediaStream>();
  const chunks = useRef<Blob[]>([]);
  const discard = useRef(false);
  const timer = useRef<ReturnType<typeof setInterval>>();
  const sessionId = useRef('');
  const operationKey = useRef('');
  const language = voiceLocale(locale);

  function stopTracks() {
    for (const track of stream.current?.getTracks() ?? []) track.stop();
    stream.current = undefined;
    if (timer.current) clearInterval(timer.current);
    timer.current = undefined;
  }

  function cancelSession() {
    const id = sessionId.current;
    sessionId.current = '';
    if (!id) return;
    void fetch(`/api/voice/${encodeURIComponent(relationshipId)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'cancel', sessionId: id, idempotencyKey: crypto.randomUUID() }),
    }).catch(() => undefined);
  }

  // Stops the microphone if the page goes away while recording.
  useEffect(
    () => () => {
      discard.current = true;
      if (recorder.current && recorder.current.state !== 'inactive') recorder.current.stop();
      stopTracks();
    },
    []
  );

  // The newest callbacks, read by effects that must only re-run when Emergency Stop changes.
  const latest = useRef({ onNote, cancelSession });
  latest.current = { onNote, cancelSession };

  useEffect(() => {
    if (!relationshipStopped) return;
    if (recorder.current && recorder.current.state !== 'inactive') recorder.current.stop();
    discard.current = true;
    stopTracks();
    latest.current.cancelSession();
    setState('idle');
    latest.current.onNote({ kind: 'error', text: 'Emergency Stop is active, so voice is off. You can still type.' });
  }, [relationshipStopped]);

  useEffect(() => {
    if (state !== 'recording') return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') cancelRecording();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  async function transcribe(audio: Blob) {
    setState('working');
    onNote({ kind: 'info', text: 'Turning your voice into text…' });
    try {
      if (!navigator.onLine) throw new Error('You are offline. Reconnect to use voice, or type your message.');
      const form = new FormData();
      form.set('audio', audio, 'voice-draft');
      form.set('sessionId', sessionId.current);
      form.set('idempotencyKey', operationKey.current);
      const uploaded = await fetch(`/api/voice/${encodeURIComponent(relationshipId)}`, { method: 'POST', body: form });
      if (!uploaded.ok) throw new Error(await problemTitle(uploaded));
      const response = await fetch(
        `/api/voice/${encodeURIComponent(relationshipId)}?sessionId=${encodeURIComponent(sessionId.current)}&resource=transcript`,
        { cache: 'no-store' }
      );
      if (!response.ok) throw new Error(await problemTitle(response));
      const result = VoiceTranscriptV1FromJSON(await response.json());
      if (!result.text) throw new Error('No words were picked up. Try again, or type your message.');
      onText(result.text);
      onNote(
        result.confidenceBand === 'HIGH' ? null : { kind: 'info', text: 'Please check the words before you send.' }
      );
    } catch (caught) {
      onNote({
        kind: 'error',
        text: caught instanceof Error ? caught.message : 'Voice is unavailable. You can type your message.',
      });
    } finally {
      cancelSession();
      setState('idle');
    }
  }

  async function start() {
    if (relationshipStopped || !language) return;
    onNote(null);
    try {
      const media = await navigator.mediaDevices.getUserMedia({ audio: true });
      operationKey.current = crypto.randomUUID();
      const create = await fetch(`/api/voice/${encodeURIComponent(relationshipId)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'create', idempotencyKey: operationKey.current, locale: language }),
      });
      if (!create.ok) {
        for (const track of media.getTracks()) track.stop();
        throw new Error(await problemTitle(create));
      }
      sessionId.current = ((await create.json()) as { sessionId: string }).sessionId;
      stream.current = media;
      chunks.current = [];
      discard.current = false;
      const mimeType = supportedMimeType();
      const next = new MediaRecorder(media, mimeType ? { mimeType } : undefined);
      next.ondataavailable = (event) => {
        if (event.data.size) chunks.current.push(event.data);
      };
      next.onstop = () => {
        stopTracks();
        if (discard.current) {
          discard.current = false;
          return;
        }
        void transcribe(new Blob(chunks.current, { type: next.mimeType || 'audio/webm' }));
      };
      recorder.current = next;
      next.start(1000);
      setElapsed(0);
      setState('recording');
      onNote({
        kind: 'info',
        text: 'Listening. Your voice is turned into text for you to edit; nothing is sent until you press send.',
      });
      timer.current = setInterval(
        () =>
          setElapsed((current) => {
            if (current + 1 >= MAX_SECONDS) {
              recorder.current?.stop();
              return MAX_SECONDS;
            }
            return current + 1;
          }),
        1000
      );
    } catch (caught) {
      stopTracks();
      cancelSession();
      setState('idle');
      const blocked = caught instanceof DOMException && ['NotAllowedError', 'SecurityError'].includes(caught.name);
      onNote({
        kind: 'error',
        text: blocked
          ? 'The microphone is blocked. Allow it in your browser, or type your message.'
          : caught instanceof Error
            ? caught.message
            : 'Voice is unavailable. You can type your message.',
      });
    }
  }

  function cancelRecording() {
    discard.current = true;
    if (recorder.current && recorder.current.state !== 'inactive') recorder.current.stop();
    stopTracks();
    cancelSession();
    setState('idle');
    onNote(null);
  }

  if (!language) return null;
  if (state === 'recording') {
    return (
      <>
        <span
          aria-label={`Recording ${formatDuration(elapsed)} of ${formatDuration(MAX_SECONDS)}`}
          className="mic-timer"
          role="timer"
        >
          {formatDuration(elapsed)}
        </span>
        <button
          aria-label="Cancel recording"
          className="mic-command"
          onClick={cancelRecording}
          title="Cancel recording"
          type="button"
        >
          <X aria-hidden="true" size={18} />
        </button>
        <button
          aria-label="Stop and write it as text"
          className="mic-command"
          data-state="recording"
          onClick={() => recorder.current?.stop()}
          title="Stop and write it as text"
          type="button"
        >
          <Square aria-hidden="true" size={18} />
        </button>
      </>
    );
  }
  return (
    <button
      aria-label={state === 'working' ? 'Turning your voice into text' : 'Speak your message'}
      className="mic-command"
      disabled={state === 'working' || relationshipStopped}
      onClick={() => void start()}
      title="Speak your message. Your voice is turned into text; nothing is sent until you press send."
      type="button"
    >
      {state === 'working' ? (
        <LoaderCircle aria-hidden="true" className="spin" size={20} />
      ) : (
        <Mic aria-hidden="true" size={20} />
      )}
    </button>
  );
}
