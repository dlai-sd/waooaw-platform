import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { useState } from 'react';
import { VoiceMic, voiceLocale, type VoiceNote } from './VoiceMic';

const relationshipId = '5f33925b-fb0c-4366-8414-7f85309639b9';
const sessionId = '11111111-1111-1111-1111-111111111111';

class RecorderMock {
  static isTypeSupported = () => true;
  state: RecordingState = 'inactive';
  mimeType = 'audio/webm';
  ondataavailable: ((event: BlobEvent) => void) | null = null;
  onstop: (() => void) | null = null;
  start() {
    this.state = 'recording';
  }
  stop() {
    this.state = 'inactive';
    this.ondataavailable?.({ data: new Blob(['voice'], { type: this.mimeType }) } as BlobEvent);
    this.onstop?.();
  }
}

function jsonResponse(body: unknown, status = 200) {
  return { ok: status >= 200 && status < 300, status, json: async () => body } as Response;
}

function transcript(confidenceBand: 'HIGH' | 'REVIEW', text: string | undefined = 'book a table for two') {
  return jsonResponse({
    schemaVersion: '1.0.0',
    sessionId,
    state: 'REVIEW_REQUIRED',
    locale: 'en-IN',
    confidenceBand,
    text,
    version: 1,
  });
}

// Answers like the voice route: create, upload, transcript, cancel.
function voiceFetch(answer: Response) {
  return jest.fn(async (url: string, init?: RequestInit) => {
    if (init?.method === 'POST' && typeof init.body === 'string') {
      return JSON.parse(init.body).action === 'create'
        ? jsonResponse({ sessionId }, 201)
        : jsonResponse({ state: 'CANCELLED' });
    }
    if (init?.method === 'POST') return jsonResponse({ state: 'TRANSCRIBING' }, 202);
    return url.includes('resource=transcript') ? answer : jsonResponse({}, 404);
  });
}

const actions = (fetchMock: jest.Mock) =>
  fetchMock.mock.calls.map(([, init]) =>
    init?.method === 'POST' && typeof init.body === 'string' ? JSON.parse(init.body).action : (init?.method ?? 'GET')
  );

function Harness({
  stopped = false,
  locale = 'en-IN',
  onText,
}: { stopped?: boolean; locale?: string; onText: (text: string) => void }) {
  const [note, setNote] = useState<VoiceNote>(null);
  return (
    <>
      <VoiceMic
        locale={locale}
        onNote={setNote}
        onText={onText}
        relationshipId={relationshipId}
        relationshipStopped={stopped}
      />
      <output>{note?.text}</output>
    </>
  );
}

beforeEach(() => {
  Object.defineProperty(globalThis.crypto, 'randomUUID', {
    configurable: true,
    value: jest.fn(() => '33333333-3333-4333-8333-333333333333'),
  });
  Object.defineProperty(global, 'MediaRecorder', { configurable: true, value: RecorderMock });
  Object.defineProperty(navigator, 'onLine', { configurable: true, value: true });
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: { getUserMedia: jest.fn(async () => ({ getTracks: () => [{ stop: jest.fn() }] })) },
  });
});

it('offers the mic only for languages that can be transcribed', () => {
  expect(voiceLocale('hi')).toBe('hi-IN');
  expect(voiceLocale('mr-IN')).toBe('mr-IN');
  expect(voiceLocale('ta')).toBeNull();
  render(<Harness locale="ta" onText={jest.fn()} />);
  expect(screen.queryByRole('button')).toBeNull();
});

it('turns the spoken words into text for the text box and discards the recording', async () => {
  const fetchMock = voiceFetch(transcript('HIGH'));
  global.fetch = fetchMock as unknown as typeof fetch;
  const onText = jest.fn();
  render(<Harness onText={onText} />);

  fireEvent.click(screen.getByRole('button', { name: 'Speak your message' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Stop and write it as text' }));

  await waitFor(() => expect(onText).toHaveBeenCalledWith('book a table for two'));
  await waitFor(() => expect(screen.getByRole('button', { name: 'Speak your message' })).toBeEnabled());
  expect(actions(fetchMock)).toEqual(['create', 'POST', 'GET', 'cancel']);
  expect(screen.getByRole('status', { hidden: true })).toBeDefined();
});

it('asks for a check of the words when the transcript is not confident, and never sends', async () => {
  global.fetch = voiceFetch(transcript('REVIEW')) as unknown as typeof fetch;
  const onText = jest.fn();
  render(<Harness onText={onText} />);

  fireEvent.click(screen.getByRole('button', { name: 'Speak your message' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Stop and write it as text' }));

  await waitFor(() => expect(onText).toHaveBeenCalled());
  expect(screen.getByText('Please check the words before you send.')).toBeTruthy();
});

it('says what to do when the microphone is blocked and leaves the text path alone', async () => {
  navigator.mediaDevices.getUserMedia = jest.fn(async () => {
    throw new DOMException('Permission denied', 'NotAllowedError');
  });
  const onText = jest.fn();
  render(<Harness onText={onText} />);

  fireEvent.click(screen.getByRole('button', { name: 'Speak your message' }));

  await waitFor(() => expect(screen.getByText(/microphone is blocked/i)).toBeTruthy());
  expect(onText).not.toHaveBeenCalled();
});

it('discards a cancelled recording without uploading it', async () => {
  const fetchMock = voiceFetch(transcript('HIGH'));
  global.fetch = fetchMock as unknown as typeof fetch;
  const onText = jest.fn();
  render(<Harness onText={onText} />);

  fireEvent.click(screen.getByRole('button', { name: 'Speak your message' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Cancel recording' }));

  await waitFor(() => expect(screen.getByRole('button', { name: 'Speak your message' })).toBeEnabled());
  expect(onText).not.toHaveBeenCalled();
  expect(actions(fetchMock)).toEqual(['create', 'cancel']);
});

it('turns voice off while Emergency Stop is active', () => {
  render(<Harness onText={jest.fn()} stopped />);
  expect(screen.getByRole('button', { name: 'Speak your message' })).toBeDisabled();
});

// covers COMP-09, COMP-10-c: processing is shown while the words are being made, and a failed transcription is visible
it('shows that the voice is being processed, then a visible failure when the transcript cannot be made (COMP-09, COMP-10-c)', async () => {
  let release: (response: Response) => void = () => undefined;
  const pending = new Promise<Response>((resolve) => {
    release = resolve;
  });
  global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
    if (init?.method === 'POST' && typeof init.body === 'string') {
      return JSON.parse(init.body).action === 'create'
        ? jsonResponse({ sessionId }, 201)
        : jsonResponse({ state: 'CANCELLED' });
    }
    if (init?.method === 'POST') return jsonResponse({ state: 'TRANSCRIBING' }, 202);
    return url.includes('resource=transcript') ? pending : jsonResponse({}, 404);
  }) as unknown as typeof fetch;
  const onText = jest.fn();
  render(<Harness onText={onText} />);

  fireEvent.click(screen.getByRole('button', { name: 'Speak your message' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Stop and write it as text' }));
  expect(await screen.findByText('Turning your voice into text…')).toBeTruthy();

  release(jsonResponse({ title: 'x' }, 500));
  await waitFor(() => expect(screen.queryByText('Turning your voice into text…')).toBeNull());
  expect(screen.getByText('x')).toBeTruthy();
  expect(onText).not.toHaveBeenCalled();
});
