// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R005
// Constitutional basis: C-059, C-063, C-101
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { TextDecoder as NodeTextDecoder } from 'node:util';
import type { ConversationMessageV1 } from '@/lib/api/generated/models/ConversationMessageV1';
import { currentPointTarget, setPointTarget } from '@/lib/conversation-events';
import { ConversationExperience } from './ConversationExperience';

const relationshipId = '5f33925b-fb0c-4366-8414-7f85309639b9';
const messageId = '4d492966-4015-40a8-b743-cc660735b1e0';

type FetchMock = jest.Mock<Promise<Response>, [RequestInfo | URL, RequestInit?]>;

function streamEvent(eventType: string, overrides: Record<string, unknown> = {}) {
  return {
    schemaVersion: '1.0',
    eventId: `event-${eventType}`,
    eventType,
    relationshipId,
    sequence: 2,
    occurredAt: '2026-08-10T10:01:00Z',
    data: eventType === 'heartbeat' ? { serverTime: '2026-08-10T10:01:00Z' } : {},
    ...overrides,
  };
}

function pendingStream(signal?: AbortSignal | null, events: unknown[] = []) {
  const queued = events.map((event) => Buffer.from(`data: ${JSON.stringify(event)}\n\n`));
  let pending:
    | {
        resolve: (result: ReadableStreamReadResult<Uint8Array>) => void;
        reject: (reason: unknown) => void;
      }
    | undefined;
  signal?.addEventListener('abort', () => pending?.reject(new DOMException('Aborted', 'AbortError')), { once: true });
  return {
    response: {
      ok: true,
      status: 200,
      body: {
        getReader: () => ({
          read: () => {
            const value = queued.shift();
            if (value) return Promise.resolve({ done: false as const, value });
            return new Promise<ReadableStreamReadResult<Uint8Array>>((resolve, reject) => {
              pending = { resolve, reject };
            });
          },
        }),
      },
    } as Response,
    push(event: unknown) {
      const value = Buffer.from(`data: ${JSON.stringify(event)}\n\n`);
      if (pending) {
        const reader = pending;
        pending = undefined;
        reader.resolve({ done: false, value });
      } else {
        queued.push(value);
      }
    },
  };
}

function streamResponse(signal?: AbortSignal | null, events: unknown[] = []) {
  return pendingStream(signal, events).response;
}

function statusResponse(status: number) {
  return { ok: false, status, body: undefined } as unknown as Response;
}

function installFetch(
  apiHandler: (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>,
  streamHandler: (input: RequestInfo | URL, init?: RequestInit) => Promise<Response> = async (_input, init) =>
    streamResponse(init?.signal),
  skillPayload: Record<string, unknown> = { skills: [{ skillId: 'campaign_planning', skillVersion: '1.0.0' }] }
): FetchMock {
  const mock = jest.fn((input: RequestInfo | URL, init?: RequestInit) => {
    if (String(input).endsWith('/skill-decisions')) return jsonResponse(skillPayload);
    return String(input).endsWith('/stream') ? streamHandler(input, init) : apiHandler(input, init);
  }) as FetchMock;
  global.fetch = mock;
  return mock;
}

function apiCalls(mock: FetchMock) {
  return mock.mock.calls.filter(
    ([input]) => !String(input).endsWith('/stream') && !String(input).endsWith('/skill-decisions')
  );
}

function streamCalls(mock: FetchMock) {
  return mock.mock.calls.filter(([input]) => String(input).endsWith('/stream'));
}

function controllableStream() {
  let stream: ReturnType<typeof pendingStream> | undefined;
  return {
    response(signal?: AbortSignal | null) {
      stream = pendingStream(signal);
      return stream.response;
    },
    push(event: unknown) {
      stream?.push(event);
    },
  };
}

const planCard = {
  schemaVersion: '1.0' as const,
  cardId: 'e2d02f31-b25f-46e7-bec5-a0cb206c02e1',
  cardType: 'PLAN' as const,
  owner: 'SHARED' as const,
  state: 'ACTIVE',
  effect: 'Sets the next agreed outcome.',
  commands: [
    {
      commandId: 'VIEW_PLAN',
      label: 'View plan',
      availability: 'AVAILABLE' as const,
      unavailableReason: 'Plan workspace is not available in this release.',
    },
  ],
  goal: 'Increase qualified enquiries',
  progressState: 'ON_TRACK',
};

const governedCards = [
  { ...planCard, cardId: 'e2d02f31-b25f-46e7-bec5-a0cb206c02e1' },
  {
    schemaVersion: '1.0' as const,
    cardId: 'ecb34c35-1b38-44c5-afdb-d5dac78aed9f',
    cardType: 'ACTION' as const,
    owner: 'CUSTOMER' as const,
    state: 'READY',
    effect: 'Starts approved customer work.',
    commands: [],
    goal: 'Approve the brief',
  },
  {
    schemaVersion: '1.0' as const,
    cardId: '71383a2e-6957-4108-b4dd-0739f59d6c87',
    cardType: 'DELIVERABLE' as const,
    owner: 'PROFESSIONAL' as const,
    state: 'DRAFT',
    effect: 'Makes the draft available for review.',
    commands: [],
    title: 'Campaign brief',
    deliverableState: 'REVIEW',
  },
  {
    schemaVersion: '1.0' as const,
    cardId: '7c2dbe82-da1c-42cd-8700-dad182132b99',
    cardType: 'DECISION' as const,
    owner: 'SHARED' as const,
    state: 'OPEN',
    effect: 'Changes the approved campaign direction.',
    commands: [],
    decisionState: 'CUSTOMER_INPUT_REQUIRED',
    authorityImpact: 'No work starts before selection.',
    alternatives: [
      {
        alternativeId: 'A',
        label: 'Continue',
        effect: 'Uses the current approved brief.',
      },
    ],
  },
];

function message(overrides: Partial<ConversationMessageV1> = {}): ConversationMessageV1 {
  return {
    schemaVersion: '1.0',
    messageId,
    relationshipId,
    sequence: 1,
    actor: 'PROFESSIONAL',
    channel: 'WEB',
    content: [
      {
        schemaVersion: '1.0',
        blockType: 'TEXT',
        text: 'Here is the current plan.',
      },
    ],
    cards: governedCards,
    deliveryState: 'ACCEPTED',
    processingState: 'RUNNING',
    evidenceState: 'PENDING',
    partial: true,
    completionReason: 'PARTIAL_FAILURE',
    acceptedAt: new Date('2026-08-10T10:00:00Z'),
    ...overrides,
  };
}

function timeline(items: ConversationMessageV1[] = [message()], overrides: Record<string, unknown> = {}) {
  return {
    schemaVersion: '1.0',
    relationshipId,
    items,
    authoritativeCursor: 'authoritative-cursor-0001',
    hasMore: false,
    serverTime: '2026-08-10T10:01:00Z',
    ...overrides,
  };
}

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response);
}

function acceptedSubmission(clientMessageId = '51885e4d-53ac-4abf-ad77-58cd127a3dc4') {
  return jsonResponse({
    schemaVersion: '1.0',
    outcome: 'ACCEPTED',
    message: message({ actor: 'CUSTOMER', clientMessageId, cards: [], partial: false }),
    executionId: '3ead2d21-f908-40b5-9510-b1e77f516d7e',
    authoritativeCursor: 'authoritative-cursor-0002',
    replayed: false,
  });
}

function postsOf(mock: FetchMock) {
  return apiCalls(mock).filter(([, init]) => init?.method === 'POST');
}

function setOnline(value: boolean) {
  Object.defineProperty(navigator, 'onLine', { configurable: true, value });
}

describe('ConversationExperience', () => {
  it('shows a message only its text, time and sent mark; never an audit word, never a runtime check button', async () => {
    const input = message({
      actor: 'CUSTOMER',
      processingState: 'RUNNING',
      deliveryState: 'ACCEPTED',
      cards: [],
    });
    installFetch(async () => jsonResponse(timeline([input])));
    render(<ConversationExperience relationshipId={relationshipId} />);

    const article = await screen.findByRole('article', { name: 'Your message' });
    expect(within(article).getByText('Here is the current plan.')).toBeVisible();
    expect(within(article).getByRole('img', { name: 'Sent' })).toBeVisible();
    expect(within(article).getByText(/\d{1,2}:\d{2}/)).toBeVisible();
    expect(screen.queryByRole('button', { name: 'Check original runtime result' })).toBeNull();
    for (const audit of ['Accepted by WAOOAW', 'Professional response complete', 'Evidence recorded'])
      expect(screen.queryByText(audit)).toBeNull();
    expect(screen.queryByLabelText('Message status')).toBeNull();
    expect(screen.queryByText('Details')).toBeNull();
  });

  beforeEach(() => {
    localStorage.clear();
    setOnline(true);
    Object.defineProperty(global, 'TextDecoder', {
      configurable: true,
      value: NodeTextDecoder,
    });
    Object.defineProperty(global.crypto, 'randomUUID', {
      configurable: true,
      value: jest
        .fn()
        .mockReturnValueOnce('00000000-0000-4000-8000-000000000001')
        .mockReturnValueOnce('00000000-0000-4000-8000-000000000002')
        .mockReturnValue('00000000-0000-4000-8000-000000000003'),
    });
  });

  afterEach(() => jest.restoreAllMocks());

  describe('conversation skills', () => {
    const trialSkill = { skillId: 'CUSTOMER_PROFILING', skillVersion: '1.0.0', basis: 'TRIAL_ADVISORY_DEFAULT' };

    it('preselects the one derived Trial skill and sends with it', async () => {
      const fetchMock = installFetch(async () => jsonResponse(timeline([])), undefined, {
        skills: [],
        conversationSkills: [trialSkill],
        conversationSkillsReason: null,
      });
      render(<ConversationExperience relationshipId={relationshipId} />);

      const select = (await screen.findByLabelText('Skill for this message')) as HTMLSelectElement;
      await waitFor(() => expect(select.value).toBe('CUSTOMER_PROFILING'));
      expect(
        screen.getByRole('option', { name: /customer profiling · 1\.0\.0 · advice only in your Trial/ })
      ).toBeVisible();
      expect(fetchMock).toHaveBeenCalledWith(`/api/relationships/${relationshipId}/skill-decisions`, expect.anything());
      fireEvent.change(screen.getByLabelText('Message your professional'), { target: { value: 'About my clinic' } });
      expect(screen.getByRole('button', { name: 'Send' })).toBeEnabled();
    });

    it('says why nothing can be sent instead of showing a silent disabled Send', async () => {
      installFetch(async () => jsonResponse(timeline([])), undefined, {
        skills: [],
        conversationSkills: [],
        conversationSkillsReason: 'TRIAL_EXPIRED',
      });
      render(<ConversationExperience relationshipId={relationshipId} />);

      expect(await screen.findByText(/Your trial has ended, so messages are closed\./)).toBeVisible();
      expect(screen.queryByText(/TRIAL_EXPIRED|Reason:/)).toBeNull();
      expect(screen.queryByLabelText('Skill for this message')).toBeNull();
      fireEvent.change(screen.getByLabelText('Message your professional'), { target: { value: 'Hello' } });
      expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled();
    });

    it('explains an empty accepted list in plain words without an internal code', async () => {
      installFetch(async () => jsonResponse(timeline([])), undefined, {
        skills: [],
        conversationSkills: [],
        conversationSkillsReason: 'NO_ACCEPTED_SKILL',
      });
      render(<ConversationExperience relationshipId={relationshipId} />);

      expect(await screen.findByText('No skills are switched on for this professional yet.')).toBeVisible();
      expect(screen.queryByText(/NO_ACCEPTED_SKILL|Reason:/)).toBeNull();
    });

    it('says work is stopped, never an internal code, when the platform names a stopped reason', async () => {
      installFetch(async () => jsonResponse(timeline([])), undefined, {
        skills: [],
        conversationSkills: [],
        conversationSkillsReason: 'STOPPED_EMERGENCY',
      });
      render(<ConversationExperience relationshipId={relationshipId} restartBy="owner" />);

      expect(await screen.findByText('Work is stopped. Nothing runs until you restart it.')).toBeVisible();
      expect(screen.getByText('The owner of this account can restart it.')).toBeVisible();
      expect(screen.queryByText(/STOPPED_EMERGENCY|NO_ACCEPTED_SKILL/)).toBeNull();
    });

    it('says work is stopped, and who to ask when that is not known, once Emergency Stop holds', async () => {
      installFetch(async () => jsonResponse(timeline([])));
      render(<ConversationExperience relationshipId={relationshipId} relationshipStopped />);

      expect(await screen.findByText('Work is stopped. Nothing runs until you restart it.')).toBeVisible();
      expect(screen.getByText('Please contact support.')).toBeVisible();
      expect(screen.getByLabelText('Message your professional')).toBeDisabled();
    });

    it('asks the customer to choose when there is more than one skill', async () => {
      installFetch(async () => jsonResponse(timeline([])), undefined, {
        skills: [],
        conversationSkills: [
          { skillId: 'campaign_planning', skillVersion: '1.0.0', basis: 'CUSTOMER_ACCEPTED' },
          { skillId: 'local_seo', skillVersion: '2.0.0', basis: 'CUSTOMER_ACCEPTED' },
        ],
        conversationSkillsReason: null,
      });
      render(<ConversationExperience relationshipId={relationshipId} />);

      const select = (await screen.findByLabelText('Skill for this message')) as HTMLSelectElement;
      await waitFor(() => expect(within(select).getAllByRole('option')).toHaveLength(3));
      expect(select.value).toBe('');
      fireEvent.change(screen.getByLabelText('Message your professional'), { target: { value: 'Hello' } });
      expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled();
      fireEvent.change(select, { target: { value: 'local_seo' } });
      expect(screen.getByRole('button', { name: 'Send' })).toBeEnabled();
    });
  });

  it('renders canonical status, partial disclosure, and keyboard-operable typed cards', async () => {
    installFetch(() => jsonResponse(timeline()));
    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByText('Here is the current plan.')).toBeVisible();
    for (const audit of ['Accepted by WAOOAW', 'Professional processing', 'Evidence pending', 'Evidence recorded'])
      expect(screen.queryByText(audit)).toBeNull();
    expect(screen.queryByLabelText('Message status')).toBeNull();
    expect(screen.getByText(/Incomplete response/)).toBeVisible();
    expect(screen.getByRole('article', { name: 'plan card' })).toHaveTextContent('Increase qualified enquiries');
    expect(screen.getByRole('article', { name: 'action card' })).toHaveTextContent('Approve the brief');
    expect(screen.getByRole('article', { name: 'deliverable card' })).toHaveTextContent('Campaign brief');
    expect(screen.getByRole('article', { name: 'decision card' })).toHaveTextContent(
      'No work starts before selection.'
    );
    expect(screen.getByRole('button', { name: 'View plan' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'View plan' })).toHaveAttribute(
      'title',
      'Plan workspace is not available in this release.'
    );
  });

  it('does not poll the timeline for evidence, because no evidence word is shown to the customer', async () => {
    jest.useFakeTimers();
    try {
      const finished = message({
        processingState: 'COMPLETED',
        partial: false,
        completionReason: 'COMPLETE',
        cards: [],
      });
      const mock = installFetch(() => jsonResponse(timeline([finished])));
      render(<ConversationExperience relationshipId={relationshipId} />);

      expect(await screen.findByText('Here is the current plan.')).toBeVisible();
      const reads = apiCalls(mock).length;
      await act(async () => {
        await jest.advanceTimersByTimeAsync(60000);
      });
      expect(apiCalls(mock).length).toBe(reads);
      expect(screen.queryByText(/Evidence/)).toBeNull();
    } finally {
      jest.useRealTimers();
    }
  });

  it('never shows an evidence word without a record identity, even in the failed-message details', async () => {
    installFetch(() =>
      jsonResponse(
        timeline([
          message({
            actor: 'CUSTOMER',
            deliveryState: 'FAILED',
            evidenceState: 'RECORDED',
            evidenceRecordId: undefined,
            cards: [],
          }),
        ])
      )
    );
    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByText('Evidence pending verification')).toBeInTheDocument();
    expect(screen.queryByText('Evidence recorded')).not.toBeInTheDocument();
  });

  it('reconciles before sending one UUID-identified contribution through same-origin BFF', async () => {
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          outcome: 'ACCEPTED',
          message: message({
            actor: 'CUSTOMER',
            clientMessageId: '51885e4d-53ac-4abf-ad77-58cd127a3dc4',
            cards: [],
            partial: false,
          }),
          executionId: '3ead2d21-f908-40b5-9510-b1e77f516d7e',
          authoritativeCursor: 'authoritative-cursor-0002',
          replayed: false,
        })
      );
    const requestMock = installFetch(fetchMock);
    render(<ConversationExperience relationshipId={relationshipId} />);

    const composer = await screen.findByLabelText('Message your professional');
    fireEvent.change(composer, {
      target: { value: 'Please summarize today.' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));

    await waitFor(() => expect(apiCalls(requestMock)).toHaveLength(3));
    expect(apiCalls(requestMock)[1][0]).toContain('afterCursor=authoritative-cursor-0001');
    const sendCall = apiCalls(requestMock)[2];
    expect(sendCall[0]).toBe(`/api/conversations/${relationshipId}`);
    expect(sendCall[0]).not.toMatch(/5001|professional-runtime|provider/i);
    expect(JSON.parse(String(sendCall[1]?.body))).toEqual(
      expect.objectContaining({
        action: 'send',
        clientMessageId: '00000000-0000-4000-8000-000000000001',
        idempotencyKey: '00000000-0000-4000-8000-000000000002',
        skillId: 'campaign_planning',
        text: 'Please summarize today.',
      })
    );
    expect(await screen.findByRole('button', { name: 'Cancel response' })).toBeVisible();
  });

  it('retains one relationship-local offline outbox and submits it after authoritative reconciliation', async () => {
    setOnline(false);
    const fetchMock = jest.fn().mockImplementationOnce(() => jsonResponse(timeline([])));
    const requestMock = installFetch(fetchMock);
    render(<ConversationExperience relationshipId={relationshipId} />);

    fireEvent.change(await screen.findByLabelText('Message your professional'), {
      target: { value: 'Queue this safely.' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));

    expect(await screen.findByRole('button', { name: 'Queued' })).toBeDisabled();
    expect(apiCalls(requestMock)).toHaveLength(1);
    expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:outbox`)).toContain('Queue this safely.');

    fetchMock
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          outcome: 'ACCEPTED',
          message: message({ actor: 'CUSTOMER', cards: [], partial: false }),
          authoritativeCursor: 'authoritative-cursor-0002',
          replayed: false,
        })
      );
    setOnline(true);
    await act(async () => window.dispatchEvent(new Event('online')));

    await waitFor(() => expect(apiCalls(requestMock)).toHaveLength(3));
    expect(apiCalls(requestMock)[1][0]).toContain('afterCursor=authoritative-cursor-0001');
    expect(JSON.parse(String(apiCalls(requestMock)[2][1]?.body))).toEqual(
      expect.objectContaining({
        idempotencyKey: '00000000-0000-4000-8000-000000000002',
        text: 'Queue this safely.',
      })
    );
    await waitFor(() => expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:outbox`)).toBeNull());
  });

  it('reuses the original retry identity only after timeline reconciliation', async () => {
    const unresolved = message({
      deliveryState: 'UNRESOLVED',
      processingState: 'FAILED',
      cards: [],
      partial: false,
    });
    localStorage.setItem(`waooaw:conversation:${relationshipId}:retry:${messageId}`, 'original-idempotency-key');
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([unresolved])))
      .mockImplementationOnce(() => jsonResponse(timeline([unresolved])))
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          outcome: 'REPLAYED',
          message: unresolved,
          authoritativeCursor: 'authoritative-cursor-0001',
          replayed: true,
        })
      );
    const requestMock = installFetch(fetchMock);
    render(<ConversationExperience relationshipId={relationshipId} />);

    fireEvent.click(await screen.findByRole('button', { name: 'Try again' }));

    await waitFor(() => expect(apiCalls(requestMock)).toHaveLength(3));
    expect(apiCalls(requestMock)[1][0]).toContain('afterCursor=authoritative-cursor-0001');
    expect(JSON.parse(String(apiCalls(requestMock)[2][1]?.body))).toEqual({
      action: 'retry',
      messageId,
      idempotencyKey: 'original-idempotency-key',
    });
  });

  it('cancels an active execution and preserves the ordinary Emergency Stop boundary', async () => {
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          outcome: 'ACCEPTED',
          message: message({ cards: [], partial: false }),
          executionId: '3ead2d21-f908-40b5-9510-b1e77f516d7e',
          authoritativeCursor: 'authoritative-cursor-0002',
          replayed: false,
        })
      )
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          state: 'CANCELLED',
          partial: true,
        })
      )
      .mockImplementationOnce(() =>
        jsonResponse(
          timeline([
            message({
              processingState: 'CANCELLED',
              partial: true,
              completionReason: 'CANCELLED',
            }),
          ])
        )
      );
    const requestMock = installFetch(fetchMock);
    render(<ConversationExperience relationshipId={relationshipId} />);

    fireEvent.change(await screen.findByLabelText('Message your professional'), { target: { value: 'Start work.' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Cancel response' }));

    await waitFor(() => expect(apiCalls(requestMock)).toHaveLength(5));
    expect(JSON.parse(String(apiCalls(requestMock)[3][1]?.body))).toEqual(
      expect.objectContaining({
        action: 'cancel',
        executionId: '3ead2d21-f908-40b5-9510-b1e77f516d7e',
      })
    );
    expect(
      localStorage.getItem(`waooaw:conversation:${relationshipId}:cancel:3ead2d21-f908-40b5-9510-b1e77f516d7e`)
    ).not.toBeNull();
    expect(screen.getByRole('button', { name: 'Cancel response' })).toBeVisible();
    expect(requestMock.mock.calls.some(([url]) => String(url).includes('emergency-stop'))).toBe(false);
  });

  it('stops stream rendering on stop.applied and paginates older canonical messages', async () => {
    const older = message({
      messageId: '341d3a3d-a1d9-4941-a64b-fe3c95513348',
      sequence: 1,
      cards: [],
      partial: false,
    });
    const newer = message({ sequence: 2, cards: [], partial: false });
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([newer], { nextCursor: 'older-page-cursor' })))
      .mockImplementationOnce(() =>
        jsonResponse(
          timeline([older], {
            authoritativeCursor: 'authoritative-cursor-0001',
          })
        )
      );
    const stream = controllableStream();
    const requestMock = installFetch(fetchMock, async (_input, init) => stream.response(init?.signal));
    render(<ConversationExperience relationshipId={relationshipId} />);

    fireEvent.click(await screen.findByRole('button', { name: 'Load earlier messages' }));
    await waitFor(() => expect(apiCalls(requestMock)[1][0]).toContain('cursor=older-page-cursor'));
    await waitFor(() => expect(screen.getAllByText('Here is the current plan.')).toHaveLength(2));

    await act(async () => stream.push(streamEvent('stop.applied')));
    expect(await screen.findByText('stopped')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled();
  });

  it('reports an initial timeline failure and settles the loading state', async () => {
    installFetch(() => jsonResponse({ title: 'Conversation is temporarily unavailable.' }, 503));
    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByRole('alert')).toHaveTextContent('Conversation is temporarily unavailable.');
    await waitFor(() => expect(screen.getByLabelText('Conversation timeline')).toHaveAttribute('aria-busy', 'false'));
    expect(screen.getByText('No messages yet. Start with a clear outcome for your professional.')).toBeVisible();
  });

  it('reconciles a saved outbox against a canonical message without resending it', async () => {
    const contribution = {
      clientMessageId: 'saved-client-message',
      idempotencyKey: 'saved-idempotency-key',
      skillId: 'campaign_planning',
      text: 'Saved contribution',
    };
    localStorage.setItem(`waooaw:conversation:${relationshipId}:draft`, contribution.text);
    localStorage.setItem(`waooaw:conversation:${relationshipId}:outbox`, JSON.stringify(contribution));
    const canonical = message({
      clientMessageId: contribution.clientMessageId,
      cards: [],
      partial: false,
    });
    const fetchMock = jest.fn(() => jsonResponse(timeline([canonical])));
    const requestMock = installFetch(fetchMock);

    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByText('Message reconciled with the authoritative timeline.')).toBeInTheDocument();
    expect(apiCalls(requestMock)).toHaveLength(1);
    expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:outbox`)).toBeNull();
    expect(screen.getByLabelText('Message your professional')).toHaveValue('');
  });

  it('submits a saved outbox after startup reconciliation and exposes a failed outcome', async () => {
    const contribution = {
      clientMessageId: 'saved-client-message',
      idempotencyKey: 'saved-idempotency-key',
      skillId: 'campaign_planning',
      text: 'Saved contribution',
    };
    localStorage.setItem(`waooaw:conversation:${relationshipId}:outbox`, JSON.stringify(contribution));
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() => jsonResponse({ title: 'Evidence could not be confirmed.' }, 503));
    installFetch(fetchMock);

    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByRole('alert')).toHaveTextContent('Evidence could not be confirmed.');
    await waitFor(() => expect(screen.getByRole('button', { name: 'Send' })).not.toHaveTextContent('Sending'));
    expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:outbox`)).not.toBeNull();
  });

  it('shows no sender names or audit words; a failed message has one sentence, one button and collapsed details', async () => {
    const settled = message({
      cards: [],
      partial: false,
      processingState: 'COMPLETED',
      evidenceState: 'RECORDED',
      evidenceRecordId: 'e2d02f31-b25f-46e7-bec5-a0cb206c0aaa',
    });
    const failed = message({
      messageId: '4d8a1b9e-3a54-4d44-8f6a-0d1a39a0f001',
      actor: 'CUSTOMER',
      content: [{ schemaVersion: '1.0', blockType: 'TEXT', text: 'Please plan my week.' }],
      cards: [],
      partial: false,
      deliveryState: 'UNRESOLVED',
      processingState: 'FAILED',
    });
    installFetch(() => jsonResponse(timeline([settled, failed])));
    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByText('Please plan my week.')).toBeVisible();
    expect(screen.queryByText('Your professional')).not.toBeInTheDocument();
    expect(screen.queryByText('You')).not.toBeInTheDocument();
    expect(screen.getByRole('article', { name: 'Reply from your professional' })).toBeInTheDocument();
    const mine = screen.getByRole('article', { name: 'Your message' });
    expect(within(mine).getByRole('img', { name: 'Not sent' })).toBeVisible();
    expect(within(mine).getByText('That did not go through. Nothing was lost. Try again.')).toBeVisible();
    expect(within(mine).getAllByRole('button', { name: /again|retry|check/i })).toHaveLength(1);
    expect(within(mine).getByRole('button', { name: 'Try again' })).toBeVisible();
    expect(screen.queryByRole('button', { name: 'Check original runtime result' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Retry original message' })).toBeNull();
    // The audit words live only in the collapsed details of the failed message.
    const details = within(mine).getByText('Details').closest('details');
    expect(details).not.toHaveAttribute('open');
    expect(within(details as HTMLElement).getByLabelText('Message status')).toHaveAttribute('data-state', 'attention');
    expect(screen.getAllByLabelText('Message status')).toHaveLength(1);
    expect(screen.queryByText('Evidence recorded')).toBeNull();
    expect(screen.queryByText('Professional response complete')).toBeNull();
  });

  it('says a failed send in the language the customer works in', async () => {
    const failed = message({
      actor: 'CUSTOMER',
      cards: [],
      partial: false,
      deliveryState: 'FAILED',
      processingState: 'FAILED',
    });
    installFetch(() => jsonResponse(timeline([failed])));
    render(<ConversationExperience relationshipId={relationshipId} voiceLocale="mr-IN" />);

    expect(await screen.findByText('ते गेले नाही. काहीही गमावलेले नाही. पुन्हा प्रयत्न करा.')).toBeVisible();
    expect(screen.getByRole('button', { name: 'पुन्हा प्रयत्न करा' })).toBeVisible();
    expect(screen.getByRole('img', { name: 'पाठवले नाही' })).toBeVisible();
  });

  it('advances read position when the timeline identifies an unread boundary', async () => {
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([message()], { unreadBoundaryMessageId: messageId })))
      .mockImplementationOnce(() => jsonResponse({ schemaVersion: '1.0' }));
    const requestMock = installFetch(fetchMock);
    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByText('Unread messages')).toBeVisible();
    await waitFor(() => expect(apiCalls(requestMock)).toHaveLength(2));
    expect(JSON.parse(String(apiCalls(requestMock)[1][1]?.body))).toEqual(
      expect.objectContaining({
        action: 'read',
        lastVisibleMessageId: messageId,
        authoritativeCursor: 'authoritative-cursor-0001',
      })
    );
  });

  it('parses typed heartbeat and delta events while preserving Last-Event-ID', async () => {
    localStorage.setItem(`waooaw:conversation:${relationshipId}:stream-cursor`, 'event-before-reload');
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline()))
      .mockImplementationOnce(() => jsonResponse(timeline()));
    const requestMock = installFetch(fetchMock, async (_input, init) =>
      streamResponse(init?.signal, [
        streamEvent('heartbeat', { eventId: 'heartbeat-1' }),
        streamEvent('response.delta', {
          eventId: 'delta-2',
          executionId: 'active-execution',
          data: { contentIndex: 0, appendText: 'Draft text', partial: true },
        }),
      ])
    );
    render(<ConversationExperience relationshipId={relationshipId} />);
    expect(await screen.findByText('Professional response updating: Draft text')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Cancel response' })).toBeVisible();
    expect((streamCalls(requestMock)[0][1]?.headers as Headers).get('Last-Event-ID')).toBe('event-before-reload');
    expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:stream-cursor`)).toBe('delta-2');
    await act(async () => window.dispatchEvent(new Event('offline')));
    expect(screen.getByText('offline')).toBeVisible();
  });

  it('reconciles once on 410, clears the expired cursor, and does not loop', async () => {
    localStorage.setItem(`waooaw:conversation:${relationshipId}:stream-cursor`, 'expired-event');
    const fetchMock = jest.fn(() => jsonResponse(timeline()));
    let streamAttempt = 0;
    const requestMock = installFetch(fetchMock, async (_input, init) => {
      streamAttempt += 1;
      return streamAttempt === 1 ? statusResponse(410) : streamResponse(init?.signal);
    });
    render(<ConversationExperience relationshipId={relationshipId} />);

    await waitFor(() => expect(streamCalls(requestMock)).toHaveLength(2));
    expect(apiCalls(requestMock)).toHaveLength(2);
    expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:stream-cursor`)).toBeNull();
    await act(async () => Promise.resolve());
    expect(streamCalls(requestMock)).toHaveLength(2);
  });

  it('restores stopped state on 423 without retrying the stream', async () => {
    const requestMock = installFetch(
      () => jsonResponse(timeline()),
      async () => statusResponse(423)
    );
    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByText('stopped')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled();
    await act(async () => Promise.resolve());
    expect(streamCalls(requestMock)).toHaveLength(1);
  });

  it('invokes an approved retry operation for an enabled typed-card command', async () => {
    const retryCard = {
      ...governedCards[1],
      commands: [
        {
          commandId: 'RETRY_MESSAGE',
          label: 'Retry governed work',
          availability: 'AVAILABLE' as const,
        },
      ],
    };
    const unresolved = message({
      deliveryState: 'UNRESOLVED',
      processingState: 'FAILED',
      cards: [retryCard],
      partial: false,
    });
    localStorage.setItem(`waooaw:conversation:${relationshipId}:retry:${messageId}`, 'original-idempotency-key');
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([unresolved])))
      .mockImplementationOnce(() => jsonResponse(timeline([unresolved])))
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          outcome: 'REPLAYED',
          message: unresolved,
          authoritativeCursor: 'cursor',
          replayed: true,
        })
      );
    const requestMock = installFetch(fetchMock);
    render(<ConversationExperience relationshipId={relationshipId} />);

    fireEvent.click(await screen.findByRole('button', { name: 'Retry governed work' }));
    await waitFor(() => expect(apiCalls(requestMock)).toHaveLength(3));
    expect(JSON.parse(String(apiCalls(requestMock)[2][1]?.body))).toEqual({
      action: 'retry',
      messageId,
      idempotencyKey: 'original-idempotency-key',
    });
  });

  it('restores active execution after reload and clears cancellation only on a terminal event', async () => {
    const stream = controllableStream();
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([message({ processingState: 'RUNNING', cards: [] })])))
      .mockImplementationOnce(() => jsonResponse(timeline([message({ processingState: 'RUNNING', cards: [] })])))
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          state: 'CANCELLED',
          partial: true,
        })
      )
      .mockImplementationOnce(() => jsonResponse(timeline([message({ processingState: 'RUNNING', cards: [] })])));
    installFetch(fetchMock, async (_input, init) => stream.response(init?.signal));
    render(<ConversationExperience relationshipId={relationshipId} />);

    await screen.findByText('Here is the current plan.');
    await act(async () =>
      stream.push(
        streamEvent('processing.started', {
          executionId: 'reloaded-execution',
        })
      )
    );
    fireEvent.click(await screen.findByRole('button', { name: 'Cancel response' }));
    await waitFor(() =>
      expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:cancel:reloaded-execution`)).not.toBeNull()
    );
    expect(screen.getByRole('button', { name: 'Cancel response' })).toBeVisible();

    await act(async () =>
      stream.push(
        streamEvent('stream.cancelled', {
          eventId: 'terminal-event',
          executionId: 'reloaded-execution',
        })
      )
    );
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Cancel response' })).not.toBeInTheDocument());
    expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:cancel:reloaded-execution`)).toBeNull();
  });

  it('retries by message id from a device without the local key and preserves cancellation identity after failure', async () => {
    const unresolved = message({
      deliveryState: 'FAILED',
      processingState: 'FAILED',
      evidenceState: 'FAILED',
      cards: [],
      partial: false,
    });
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([unresolved])))
      .mockImplementationOnce(() => jsonResponse(timeline([unresolved])))
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          outcome: 'ACCEPTED',
          message: message({ cards: [], partial: false }),
          authoritativeCursor: 'authoritative-cursor-0002',
          replayed: false,
        })
      )
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() =>
        jsonResponse({
          schemaVersion: '1.0',
          outcome: 'ACCEPTED',
          message: message({ cards: [], partial: false }),
          executionId: '3ead2d21-f908-40b5-9510-b1e77f516d7e',
          authoritativeCursor: 'authoritative-cursor-0003',
          replayed: false,
        })
      )
      .mockImplementationOnce(() => jsonResponse({}, 503));
    const requestMock = installFetch(fetchMock);
    render(<ConversationExperience relationshipId={relationshipId} />);

    fireEvent.click(await screen.findByRole('button', { name: 'Try again' }));
    await waitFor(() => expect(apiCalls(requestMock)).toHaveLength(3));
    expect(JSON.parse(String(apiCalls(requestMock)[2][1]?.body))).toEqual({
      action: 'retry',
      messageId,
      idempotencyKey: expect.stringMatching(/^[0-9a-f-]{36}$/),
    });
    expect(screen.queryByRole('alert')).toBeNull();

    fireEvent.change(screen.getByLabelText('Message your professional'), {
      target: { value: 'Start cancellable work.' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Cancel response' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('The conversation outcome is unknown.');
    expect(
      localStorage.getItem(`waooaw:conversation:${relationshipId}:cancel:3ead2d21-f908-40b5-9510-b1e77f516d7e`)
    ).not.toBeNull();
  });

  it('lets a fresh device send a new message while an older one is unresolved', async () => {
    const unresolved = message({ deliveryState: 'UNRESOLVED', processingState: 'FAILED', cards: [], partial: false });
    installFetch(async () => jsonResponse(timeline([unresolved])));
    render(<ConversationExperience relationshipId={relationshipId} />);

    await screen.findByRole('button', { name: 'Try again' });
    fireEvent.change(screen.getByLabelText('Message your professional'), { target: { value: 'Another try' } });
    expect(screen.getByRole('button', { name: 'Send' })).toBeEnabled();
  });

  it('adopts a stored message after a 503 so Send is not stuck', async () => {
    const stored = message({
      actor: 'CUSTOMER',
      clientMessageId: '00000000-0000-4000-8000-000000000001',
      deliveryState: 'UNRESOLVED',
      processingState: 'FAILED',
      cards: [],
      partial: false,
    });
    const fetchMock = jest
      .fn()
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() => jsonResponse(timeline([])))
      .mockImplementationOnce(() => jsonResponse({ title: 'Temporarily unavailable.' }, 503))
      .mockImplementationOnce(() => jsonResponse(timeline([stored])));
    installFetch(fetchMock);
    render(<ConversationExperience relationshipId={relationshipId} />);

    fireEvent.change(await screen.findByLabelText('Message your professional'), { target: { value: 'Hello' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Temporarily unavailable.');
    await waitFor(() => expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:outbox`)).toBeNull());
    fireEvent.change(screen.getByLabelText('Message your professional'), { target: { value: 'Again' } });
    expect(screen.getByRole('button', { name: 'Send' })).toBeEnabled();
    expect(screen.getAllByText('Try again')).toHaveLength(1);
  });

  it('asks the customer to enable a skill, links to where, and keeps the draft', async () => {
    installFetch(async (_url, init) =>
      init?.method === 'POST'
        ? jsonResponse({ title: 'Enable a skill first.', code: 'CONVERSATION_STATE_CONFLICT' }, 409)
        : jsonResponse(timeline([]))
    );
    render(<ConversationExperience relationshipId={relationshipId} />);

    fireEvent.change(await screen.findByLabelText('Message your professional'), { target: { value: 'Hello' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('Enable a skill first.');
    expect(within(alert).getByRole('link', { name: 'Choose skills for this agent' })).toHaveAttribute(
      'href',
      `/relationships/${relationshipId}#skill-decisions-title`
    );
    expect(localStorage.getItem(`waooaw:conversation:${relationshipId}:outbox`)).toBeNull();
    expect(screen.getByLabelText('Message your professional')).toHaveValue('Hello');
    expect(screen.getByRole('button', { name: 'Send' })).toBeEnabled();
  });

  it('shows the runtime system text when the accepted skill has no conversation operation', async () => {
    const text =
      'The admitted skill has no supported conversation operation. No professional work or workspace change was completed. Review the available task in the secure portal.';
    installFetch(async () =>
      jsonResponse(
        timeline([
          message({
            actor: 'SYSTEM',
            content: [{ schemaVersion: '1.0', blockType: 'TEXT', text }],
            deliveryState: 'ACCEPTED',
            processingState: 'FAILED',
            cards: [],
            partial: false,
          }),
        ])
      )
    );
    render(<ConversationExperience relationshipId={relationshipId} />);

    expect(await screen.findByText(text)).toBeVisible();
    expect(screen.getByRole('article', { name: 'Message from WAOOAW' })).toBeVisible();
  });

  describe('workbench variant', () => {
    const accepted = () =>
      jsonResponse({
        schemaVersion: '1.0',
        outcome: 'ACCEPTED',
        message: message({
          actor: 'CUSTOMER',
          clientMessageId: '51885e4d-53ac-4abf-ad77-58cd127a3dc4',
          cards: [],
          partial: false,
        }),
        executionId: '3ead2d21-f908-40b5-9510-b1e77f516d7e',
        authoritativeCursor: 'authoritative-cursor-0002',
        replayed: false,
      });
    const posts = (mock: FetchMock) => apiCalls(mock).filter(([, init]) => init?.method === 'POST');
    const workbench = (
      <ConversationExperience
        aboveComposer={<div>Sections row</div>}
        heading="Plan the next steps"
        relationshipId={relationshipId}
        variant="workbench"
      />
    );

    it('shows the stage heading and the above-composer slot, and a compact icon-only composer with a mic', async () => {
      installFetch(async () => jsonResponse(timeline([])));
      render(workbench);

      expect(await screen.findByRole('heading', { name: 'Plan the next steps' })).toBeVisible();
      expect(screen.queryByText('Work with your professional')).not.toBeInTheDocument();
      expect(screen.queryByText('Conversation')).not.toBeInTheDocument();
      expect(screen.queryByText('Record a message')).not.toBeInTheDocument();
      // The only checkbox is the Celebrations switch (WC205-R011); nothing else is a toggle in the header.
      expect(screen.getAllByRole('checkbox').map((box) => box.parentElement?.textContent)).toEqual(['Celebrations']);
      const draft = screen.getByLabelText('Message your professional');
      expect(screen.getByText('Sections row').compareDocumentPosition(draft)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
      expect(screen.getByText('Enter to send, Shift+Enter for a new line')).toBeVisible();
      const send = screen.getByRole('button', { name: 'Send' });
      expect(send).toHaveTextContent('');
      const mic = screen.getByRole('button', { name: 'Speak your message' });
      expect(mic.compareDocumentPosition(send)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
      await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveClass('visually-hidden'));
      expect(screen.getByText('Skill for this message')).toHaveClass('visually-hidden');
    });

    it('sends on Enter but only inserts a new line on Alt+Enter and Shift+Enter', async () => {
      const mock = installFetch(async (_url, init) =>
        init?.method === 'POST' ? accepted() : jsonResponse(timeline([]))
      );
      render(workbench);
      const draft = await screen.findByLabelText('Message your professional');
      await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveValue('campaign_planning'));

      fireEvent.change(draft, { target: { value: 'Line one' } });
      fireEvent.keyDown(draft, { key: 'Enter', altKey: true });
      expect(draft).toHaveValue('Line one\n');
      expect(fireEvent.keyDown(draft, { key: 'Enter', shiftKey: true })).toBe(true);
      expect(posts(mock)).toHaveLength(0);

      fireEvent.change(draft, { target: { value: 'Please summarize today.' } });
      fireEvent.keyDown(draft, { key: 'Enter' });
      await waitFor(() => expect(posts(mock)).toHaveLength(1));
      expect(JSON.parse(String(posts(mock)[0][1]?.body))).toEqual(
        expect.objectContaining({ action: 'send', text: 'Please summarize today.' })
      );
    });

    it('does not send an empty draft on Enter', async () => {
      const mock = installFetch(async () => jsonResponse(timeline([])));
      render(workbench);
      const draft = await screen.findByLabelText('Message your professional');
      await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveValue('campaign_planning'));

      fireEvent.keyDown(draft, { key: 'Enter' });
      expect(posts(mock)).toHaveLength(0);
    });
  });

  it('sends on Enter in the default variant, as in every other variant', async () => {
    const mock = installFetch(async (_url, init) =>
      init?.method === 'POST' ? acceptedSubmission() : jsonResponse(timeline([]))
    );
    render(<ConversationExperience relationshipId={relationshipId} />);
    const draft = await screen.findByLabelText('Message your professional');
    await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveValue('campaign_planning'));

    fireEvent.change(draft, { target: { value: 'Please summarize today.' } });
    fireEvent.keyDown(draft, { key: 'Enter' });

    await waitFor(() => expect(postsOf(mock)).toHaveLength(1));
    expect(screen.getByText('Work with your professional')).toBeVisible();
  });

  describe('one keyboard rule for the box (K-01, G-11)', () => {
    it('starts a new line on Shift+Enter and Alt+Enter, never sends an empty box, and says so in its hint', async () => {
      const mock = installFetch(async (_url, init) =>
        init?.method === 'POST' ? acceptedSubmission() : jsonResponse(timeline([]))
      );
      render(<ConversationExperience relationshipId={relationshipId} />);
      const draft = await screen.findByLabelText('Message your professional');
      await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveValue('campaign_planning'));
      expect(screen.getByText('Enter to send, Shift+Enter for a new line')).toBeVisible();

      fireEvent.keyDown(draft, { key: 'Enter' });
      fireEvent.change(draft, { target: { value: '   ' } });
      fireEvent.keyDown(draft, { key: 'Enter' });
      fireEvent.change(draft, { target: { value: 'Line one' } });
      fireEvent.keyDown(draft, { key: 'Enter', altKey: true });
      expect(draft).toHaveValue('Line one\n');
      expect(fireEvent.keyDown(draft, { key: 'Enter', shiftKey: true })).toBe(true);
      expect(postsOf(mock)).toHaveLength(0);
    });

    it('never sends while an input method editor is composing', async () => {
      const mock = installFetch(async () => jsonResponse(timeline([])));
      render(<ConversationExperience relationshipId={relationshipId} />);
      const draft = await screen.findByLabelText('Message your professional');
      await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveValue('campaign_planning'));

      fireEvent.change(draft, { target: { value: 'नमस्ते' } });
      fireEvent.keyDown(draft, { key: 'Enter', isComposing: true });
      fireEvent.keyDown(draft, { key: 'Enter', keyCode: 229 });

      expect(postsOf(mock)).toHaveLength(0);
      expect(draft).toHaveValue('नमस्ते');
    });

    it.each([
      ['hi-IN', 'भेजने के लिए Enter, नई पंक्ति के लिए Shift+Enter'],
      ['mr-IN', 'पाठवण्यासाठी Enter, नवीन ओळीसाठी Shift+Enter'],
    ])('says it in %s', async (voiceLocale, hint) => {
      installFetch(async () => jsonResponse(timeline([])));
      render(<ConversationExperience relationshipId={relationshipId} voiceLocale={voiceLocale} />);

      expect(await screen.findByText(hint)).toBeVisible();
    });
  });

  describe('the skill choice and the composer (S-02, J-04)', () => {
    it('keeps the choice of skill behind one menu button and opens it when Enter is pressed before a choice', async () => {
      installFetch(async () => jsonResponse(timeline([])), undefined, {
        skills: [],
        conversationSkills: [
          { skillId: 'campaign_planning', skillVersion: '1.0.0', basis: 'CUSTOMER_ACCEPTED' },
          { skillId: 'local_seo', skillVersion: '2.0.0', basis: 'CUSTOMER_ACCEPTED' },
        ],
        conversationSkillsReason: null,
      });
      render(<ConversationExperience relationshipId={relationshipId} />);
      const draft = await screen.findByLabelText('Message your professional');
      await screen.findByLabelText('Skill for this message');
      const button = screen.getByRole('button', { name: 'Options for this message' });
      expect(button).toHaveAttribute('aria-expanded', 'false');
      expect(screen.getByText('Choose a skill in the options menu to send.')).toBeVisible();

      fireEvent.change(draft, { target: { value: 'Hello' } });
      fireEvent.keyDown(draft, { key: 'Enter' });
      expect(button).toHaveAttribute('aria-expanded', 'true');
      fireEvent.keyDown(draft, { key: 'Escape' });
      expect(button).toHaveAttribute('aria-expanded', 'false');
    });
  });

  describe('failed sends and checks (C-03, C-05, G-16)', () => {
    const sendOnce = async (text: string) => {
      const draft = await screen.findByLabelText('Message your professional');
      await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveValue('campaign_planning'));
      fireEvent.change(draft, { target: { value: text } });
      fireEvent.click(screen.getByRole('button', { name: 'Send' }));
      return draft;
    };

    it('says a refusal plainly with its reference, offers no retry, and puts the words back to edit', async () => {
      installFetch(async (_url, init) =>
        init?.method === 'POST'
          ? jsonResponse(
              {
                code: 'CONVERSATION_REQUEST_REFUSED',
                title: 'This message could not be saved.',
                correlationId: 'ref-123',
              },
              409
            )
          : jsonResponse(timeline([]))
      );
      render(<ConversationExperience relationshipId={relationshipId} />);
      const draft = await sendOnce('Please summarize today.');

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent('This message could not be saved.');
      expect(alert).toHaveTextContent('Reference: ref-123');
      expect(alert).not.toHaveTextContent('CONVERSATION_REQUEST_REFUSED');
      expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull();
      fireEvent.change(draft, { target: { value: '' } });
      fireEvent.click(within(alert).getByRole('button', { name: 'Edit and send again' }));
      expect(draft).toHaveValue('Please summarize today.');
      expect(screen.queryByRole('alert')).toBeNull();
    });

    it('keeps Retry for an outage, says when to try again, and offers no edit', async () => {
      installFetch(async (_url, init) =>
        init?.method === 'POST'
          ? jsonResponse(
              {
                code: 'CONVERSATION_EXECUTION_UNAVAILABLE',
                title: 'Conversation is temporarily unavailable.',
                retryAfterSeconds: 30,
              },
              503
            )
          : jsonResponse(timeline([]))
      );
      render(<ConversationExperience relationshipId={relationshipId} />);
      await sendOnce('Please summarize today.');

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent('You can try again in 30 seconds.');
      expect(within(alert).queryByRole('button', { name: 'Edit and send again' })).toBeNull();
      expect(await screen.findByRole('button', { name: 'Try again' })).toBeVisible();
    });

    it('clears the failure as soon as a later send is accepted', async () => {
      let sends = 0;
      installFetch(async (_url, init) => {
        if (init?.method !== 'POST') return jsonResponse(timeline([]));
        sends += 1;
        return sends === 1
          ? jsonResponse({ code: 'CONVERSATION_REQUEST_REFUSED', title: 'This message could not be saved.' }, 409)
          : acceptedSubmission();
      });
      render(<ConversationExperience relationshipId={relationshipId} />);
      await sendOnce('Please summarize today.');
      expect(await screen.findByRole('alert')).toHaveTextContent('This message could not be saved.');

      fireEvent.click(screen.getByRole('button', { name: 'Send' }));

      await waitFor(() => expect(screen.queryByRole('alert')).toBeNull());
    });

    it('says a refused retry plainly and offers only to edit, never a second retry', async () => {
      const sent = message({
        actor: 'CUSTOMER',
        deliveryState: 'FAILED',
        processingState: 'FAILED',
        cards: [],
        content: [{ schemaVersion: '1.0', blockType: 'TEXT', text: 'Please summarize today.' }],
      });
      installFetch(async (_url, init) =>
        init?.method === 'POST'
          ? jsonResponse({ code: 'CONVERSATION_REQUEST_REFUSED', title: 'This message could not be saved.' }, 409)
          : jsonResponse(timeline([sent]))
      );
      render(<ConversationExperience relationshipId={relationshipId} />);

      fireEvent.click(await screen.findByRole('button', { name: 'Try again' }));

      expect(
        await screen.findByText('That could not be sent as it is. Nothing was lost. Edit it and send it again.')
      ).toBeVisible();
      expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull();
      const mine = screen.getByRole('article', { name: 'Your message' });
      fireEvent.click(within(mine).getByRole('button', { name: 'Edit and send again' }));
      expect(screen.getByLabelText('Message your professional')).toHaveValue('Please summarize today.');
    });
  });

  describe('pointing at a tile (J-02, J-03)', () => {
    const tile = { outputId: 'induction', targetId: 'instagram', label: 'Our Instagram', state: 'SEEN' };
    afterEach(() => {
      act(() => setPointTarget(null, 'cleared'));
    });

    it('shows the tile as a chip with its own placeholder, and the quick answers send exact words with the tile', async () => {
      const mock = installFetch(async (_url, init) =>
        init?.method === 'POST'
          ? acceptedSubmission('00000000-0000-4000-8000-000000000001')
          : jsonResponse(timeline([]))
      );
      render(<ConversationExperience relationshipId={relationshipId} />);
      const draft = await screen.findByLabelText('Message your professional');
      await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveValue('campaign_planning'));

      act(() => setPointTarget(tile));
      expect(screen.getByText('Our Instagram')).toBeVisible();
      expect(draft).toHaveAttribute('placeholder', 'Tell me about Our Instagram, or press Esc to let it go');
      fireEvent.click(screen.getByRole('button', { name: 'Yes, that is right' }));

      await waitFor(() => expect(postsOf(mock)).toHaveLength(1));
      expect(JSON.parse(String(postsOf(mock)[0][1]?.body))).toEqual(
        expect.objectContaining({
          text: 'Yes, that is right',
          pointTarget: { outputId: 'induction', targetId: 'instagram' },
        })
      );
      expect(await screen.findByText('Pointing at: Our Instagram')).toBeVisible();
      expect(screen.queryByRole('button', { name: 'Stop pointing at Our Instagram' })).toBeNull();
    });

    it('offers no quick answers unless the tile is waiting for the customer, and lets go on Escape or the chip', async () => {
      installFetch(async () => jsonResponse(timeline([])));
      render(<ConversationExperience relationshipId={relationshipId} />);
      const draft = await screen.findByLabelText('Message your professional');

      act(() => setPointTarget({ outputId: 'induction', targetId: 'instagram', label: 'Our Instagram' }));
      expect(screen.queryByRole('group', { name: 'Quick answers' })).toBeNull();
      fireEvent.keyDown(draft, { key: 'Escape' });
      expect(currentPointTarget()).toBeNull();
      expect(screen.queryByText('Our Instagram')).toBeNull();

      act(() => setPointTarget(tile));
      fireEvent.click(screen.getByRole('button', { name: 'Stop pointing at Our Instagram' }));
      expect(currentPointTarget()).toBeNull();
    });

    it('keeps a pinned tile pointed across a sent message until it is unpinned (M01-04, BP03-03)', async () => {
      const mock = installFetch(async (_url, init) =>
        init?.method === 'POST'
          ? acceptedSubmission('00000000-0000-4000-8000-000000000002')
          : jsonResponse(timeline([]))
      );
      render(<ConversationExperience relationshipId={relationshipId} />);
      await waitFor(() => expect(screen.getByLabelText('Skill for this message')).toHaveValue('campaign_planning'));
      act(() => setPointTarget(tile));
      const pin = screen.getByRole('button', { name: 'Keep pointing at Our Instagram for my next messages' });
      expect(pin).toHaveAttribute('aria-pressed', 'false');
      fireEvent.click(pin);
      expect(pin).toHaveAttribute('aria-pressed', 'true');
      fireEvent.click(screen.getByRole('button', { name: 'Yes, that is right' }));
      await waitFor(() => expect(postsOf(mock)).toHaveLength(1));
      expect(currentPointTarget()).toEqual(expect.objectContaining({ targetId: 'instagram' }));
      expect(screen.getByText('Our Instagram')).toBeVisible();
      fireEvent.click(pin);
      expect(pin).toHaveAttribute('aria-pressed', 'false');
      act(() => setPointTarget(null, 'sent'));
      expect(currentPointTarget()).toBeNull();
    });
  });
});
