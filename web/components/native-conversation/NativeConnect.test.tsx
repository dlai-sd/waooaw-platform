// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { navigateTo } from '@/components/connections/navigate';
import {
  publishConversationActivity,
  publishOutputDeclared,
  publishOwnerMessage,
  setPointTarget,
  subscribeConnectionOffer,
} from '@/lib/conversation-events';
import { connectionCopyCatalogues } from '@/lib/native-conversation/connection-copy';
import { asksToConnectGoogle, offerTurnKey, readOfferConnection } from '@/lib/native-conversation/connection-offer';
import { type OutputsResponse, parseOutputsResponse } from '@/lib/native-conversation/outputs';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { NativeWorkspace } from './NativeWorkspace';

jest.mock('@/components/connections/navigate', () => ({
  ...jest.requireActual('@/components/connections/navigate'),
  navigateTo: jest.fn(),
}));

const celebratedKey = 'waooaw:native:connected-piece-celebrated';
const connectingKey = 'waooaw:native:connecting';

const piece = (pieceId: string, label: string, state: string, extra: Record<string, unknown> = {}) => ({
  pieceId,
  categoryId: 'matter',
  label,
  needed: true,
  weight: 1,
  state,
  value: '',
  basis: null,
  sourceLine: '',
  ...extra,
});

// An agent of no particular domain: the page piece and its words come from the declaration only.
const puzzle = (
  outputId = '0001',
  pieces: Record<string, unknown>[] = [
    piece('kind', 'Kind of matter', 'CONFIRMED', { value: 'Tenancy' }),
    piece('page', 'Our page', 'WAIT', { connectsVia: 'google' }),
  ]
): OutputDeclaration => ({
  outputId,
  componentId: 'intake',
  componentKind: 'PUZZLE',
  kindVersion: 1,
  data: {
    phase: 'OPEN',
    categories: [{ categoryId: 'matter', label: 'Our matter', optional: false, hueIndex: 1 }],
    pieces,
    links: [],
    progress: { inPlace: 1, total: pieces.length, neededDone: 1, neededOf: pieces.length },
    recent: { landed: [], found: [], completed: [] },
  },
});

const answer = (extra: Record<string, unknown> = {}, declaration: OutputDeclaration = puzzle()): OutputsResponse =>
  parseOutputsResponse({
    outputs: [declaration],
    switchOn: true,
    tabs: { induct: 'OPEN', goals: 'OPEN', operations: 'LOCKED' },
    ...extra,
  }) as OutputsResponse;

const reply = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body }) as Response;
const googleConnection = (status: string) => ({
  id: 'c-1',
  provider: 'google',
  status,
  accountName: 'Our page',
  accountId: 'a',
  scopes: [],
  expiresAt: null,
  connectedAt: null,
});

function wire(wiring: { connections?: unknown; outputs?: unknown } = {}) {
  global.fetch = jest.fn(async (url: string | URL) => {
    const href = String(url);
    if (href === '/api/provider-connections')
      return wiring.connections === undefined ? reply(503, {}) : reply(200, wiring.connections);
    if (href === '/api/provider-connections/platforms') return reply(503, {});
    if (href.endsWith('/workspace/outputs'))
      return wiring.outputs === undefined ? reply(503, {}) : reply(200, wiring.outputs);
    return reply(503, {});
  }) as unknown as typeof fetch;
}

function reduceMotion(reduce: boolean) {
  window.matchMedia = ((query: string) => ({
    matches: reduce && query.includes('reduce'),
    media: query,
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
  })) as never;
}

const card = () => screen.queryByRole('heading', { name: 'Connect our Google page' });
const startCalled = () =>
  jest.mocked(global.fetch).mock.calls.some(([url]) => String(url) === '/api/provider-connections/google/start');
const comeBack = () =>
  act(() => {
    window.dispatchEvent(new Event('focus'));
  });
// Lets the reads of the connection list finish.
const settle = () =>
  act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 40));
  });

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  reduceMotion(true);
  setPointTarget(null, 'cleared');
  wire({ connections: [] });
});

describe('connect by asking: the server says so (R067)', () => {
  it('reads the structured offer tolerantly: google in any case, and nothing for anything else', () => {
    expect(readOfferConnection({ offerConnection: 'google' })).toBe('google');
    expect(readOfferConnection({ offerConnection: 'GOOGLE' })).toBe('google');
    for (const value of [
      {},
      null,
      'google',
      { offerConnection: 'facebook' },
      { offerConnection: true },
      { offerConnection: ['google'] },
    ])
      expect(readOfferConnection(value)).toBeNull();
    expect(offerTurnKey({ turnId: 't-9' }, 'x')).toBe('t-9');
    expect(offerTurnKey({}, 'x')).toBe('x');
    expect(parseOutputsResponse({ outputs: [], offerConnection: 'google' })).toMatchObject({
      offerConnection: 'google',
    });
    expect(parseOutputsResponse({ outputs: [], offerConnection: 'other' })).not.toHaveProperty('offerConnection');
  });

  it('shows the Connect card straight away on the event, wherever we are, and connects nothing', async () => {
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    expect(card()).not.toBeInTheDocument();

    act(() => publishOutputDeclared({ declaration: puzzle('0002'), fallback: [], offerConnection: 'google' }));

    expect(card()).toBeInTheDocument();
    expect(navigateTo).not.toHaveBeenCalled();
    expect(startCalled()).toBe(false);
  });

  it('shows it once for each turn and never again after “Not now”', async () => {
    const offers: unknown[] = [];
    const stop = subscribeConnectionOffer((offer) => offers.push(offer));
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    await waitFor(() => expect(global.fetch).toHaveBeenCalled());

    act(() => publishOutputDeclared({ declaration: puzzle('0002'), offerConnection: 'google' }));
    act(() => publishOutputDeclared({ declaration: puzzle('0002'), offerConnection: 'google' }));
    expect(offers).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: 'Not now' }));
    expect(card()).not.toBeInTheDocument();
    act(() => publishOutputDeclared({ declaration: puzzle('0003'), offerConnection: 'google' }));
    expect(offers).toHaveLength(1);
    expect(card()).not.toBeInTheDocument();
    stop();
  });

  it('shows nothing when the key is absent, and nothing when Google is already connected', async () => {
    const offers: unknown[] = [];
    const stop = subscribeConnectionOffer((offer) => offers.push(offer));
    wire({ connections: [googleConnection('CONNECTED')] });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    await screen.findByText('I can see our page now.');

    act(() => publishOutputDeclared({ declaration: puzzle('0002'), fallback: [] }));
    act(() => publishOutputDeclared({ declaration: puzzle('0003'), offerConnection: 'google' }));

    expect(offers).toHaveLength(0);
    expect(card()).not.toBeInTheDocument();
    stop();
  });

  it('shows it from the latest outputs answer after a finished turn, once for that turn', async () => {
    const offers: unknown[] = [];
    const stop = subscribeConnectionOffer((offer) => offers.push(offer));
    wire({
      connections: [],
      outputs: {
        outputs: [puzzle('0002')],
        switchOn: true,
        tabs: { induct: 'OPEN', goals: 'OPEN', operations: 'LOCKED' },
        offerConnection: 'google',
      },
    });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    expect(card()).not.toBeInTheDocument();

    act(() => publishConversationActivity('done'));
    await waitFor(() => expect(card()).toBeInTheDocument());
    act(() => publishConversationActivity('done'));
    await waitFor(() =>
      expect(
        jest.mocked(global.fetch).mock.calls.filter(([url]) => String(url).endsWith('/workspace/outputs'))
      ).toHaveLength(2)
    );
    await settle();

    expect(offers).toHaveLength(1);
    stop();
  });

  it('does not offer on the page as first drawn: an old answer never nags', async () => {
    const offers: unknown[] = [];
    const stop = subscribeConnectionOffer((offer) => offers.push(offer));
    render(<NativeWorkspace initial={answer({ offerConnection: 'google' })} locale="en" relationshipId="r-1" />);
    await waitFor(() => expect(global.fetch).toHaveBeenCalled());

    expect(offers).toHaveLength(0);
    stop();
  });
});

describe('connect by asking: the plain request in our own words (R067)', () => {
  it.each([
    ['en', 'Can I connect my Google page?', true],
    ['en', 'please link our google business page', true],
    ['en', 'What do the Google reviews say?', false],
    ['en', 'I want to connect my phone', false],
    ['hi', 'क्या मैं अपना गूगल पेज जोड़ सकता हूँ?', true],
    ['hi', 'क्या मैं Google पेज जोडूँ', true],
    ['hi', 'गूगल पर हमारी समीक्षाएँ क्या हैं', false],
    ['mr', 'मी आमचे गूगल पान जोडू का?', true],
    ['mr', 'आमचे Google पान जोडा', true],
    ['mr', 'आमचे पान जोडा', false],
  ])('%s: %j asks to connect = %s', (_language, text, asks) => {
    expect(asksToConnectGoogle(text)).toBe(asks);
  });

  it.each([
    ['en', 'Can I connect my Google page?'],
    ['hi', 'क्या मैं अपना गूगल पेज जोड़ सकता हूँ?'],
    ['mr', 'मी आमचे गूगल पान जोडू का?'],
  ])(
    'shows the card straight away when we type it in %s, even after “Not now”, and connects nothing',
    async (_language, text) => {
      render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
      await waitFor(() => expect(global.fetch).toHaveBeenCalled());
      expect(card()).not.toBeInTheDocument();

      act(() => publishOwnerMessage(text));
      expect(card()).toBeInTheDocument();
      fireEvent.click(screen.getByRole('button', { name: 'Not now' }));
      expect(card()).not.toBeInTheDocument();
      act(() => publishOwnerMessage(text));

      expect(card()).toBeInTheDocument();
      expect(navigateTo).not.toHaveBeenCalled();
      expect(startCalled()).toBe(false);
    }
  );

  it('shows nothing for a message that only mentions Google, or when Google is already connected', async () => {
    wire({ connections: [googleConnection('CONNECTED')] });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    await screen.findByText('I can see our page now.');

    act(() => publishOwnerMessage('Can I connect my Google page?'));
    act(() => publishOwnerMessage('How are the Google reviews?'));

    expect(card()).not.toBeInTheDocument();
  });
});

describe('the Google page piece when connected (R067)', () => {
  const connectedSource = [
    { sourceId: 'google', label: 'Our Google page', state: 'CONNECTED', asOf: '2026-12-18T09:00:00Z' },
  ];
  const pageSnap = () => document.querySelector('.nt-pc.snap[data-piece="page"]');
  const pageGroup = () => document.querySelector('[data-piece="page"]') as HTMLElement;

  it('shows a plain “Connected, read-only” line on the piece whose declaration says it connects via Google, and only that piece', () => {
    render(<NativeWorkspace initial={answer({ sources: connectedSource })} locale="en" relationshipId="r-1" />);

    expect(within(pageGroup()).getByText('Connected, read-only')).toBeInTheDocument();
    expect(pageGroup()).toHaveClass('conn');
    expect(pageGroup().getAttribute('aria-label')).toContain('Connected, read-only');
    expect(
      within(document.querySelector('[data-piece="kind"]') as HTMLElement).queryByText('Connected, read-only')
    ).not.toBeInTheDocument();
  });

  it('shows no line while the source is not connected, or when it is another source that is', () => {
    const read = [{ sourceId: 'google', label: 'Our Google page', state: 'READ' }];
    const other = [{ sourceId: 'own-site', label: 'Our site', state: 'CONNECTED' }];
    const first = render(<NativeWorkspace initial={answer({ sources: read })} locale="en" relationshipId="r-1" />);
    expect(screen.queryByText('Connected, read-only')).not.toBeInTheDocument();
    first.unmount();
    render(<NativeWorkspace initial={answer({ sources: other })} locale="en" relationshipId="r-1" />);
    expect(screen.queryByText('Connected, read-only')).not.toBeInTheDocument();
  });

  it('shows the line for a piece with no declared connection never, even when Google is connected', async () => {
    wire({ connections: [googleConnection('CONNECTED')] });
    render(
      <NativeWorkspace
        initial={answer({}, puzzle('0001', [piece('kind', 'Kind of matter', 'CONFIRMED')]))}
        locale="en"
        relationshipId="r-1"
      />
    );

    await screen.findByText('I can see our page now.');
    expect(screen.queryByText('Connected, read-only')).not.toBeInTheDocument();
  });

  it('lights up and snaps in with the celebration when Google turns connected on this page', async () => {
    reduceMotion(false);
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    await settle();

    wire({ connections: [googleConnection('CONNECTED')] });
    comeBack();

    await waitFor(() => expect(within(pageGroup()).getByText('Connected, read-only')).toBeInTheDocument());
    await waitFor(() => expect(pageSnap()).not.toBeNull());
    expect(document.querySelector('.nt-burst')).not.toBeNull();
    expect(window.sessionStorage.getItem(celebratedKey)).toBe('1');
  });

  it('celebrates when we come back from Google’s own screen, where the page opens already connected', async () => {
    reduceMotion(false);
    window.sessionStorage.setItem(connectingKey, '1');
    wire({ connections: [googleConnection('CONNECTED')] });
    render(<NativeWorkspace initial={answer({ sources: connectedSource })} locale="en" relationshipId="r-1" />);

    await waitFor(() => expect(pageSnap()).not.toBeNull());
    expect(window.sessionStorage.getItem(connectingKey)).toBeNull();
  });

  it('plays once in a session: a second time it turns connected, the line shows and nothing snaps', async () => {
    reduceMotion(false);
    window.sessionStorage.setItem(celebratedKey, '1');
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    await settle();

    wire({ connections: [googleConnection('CONNECTED')] });
    comeBack();

    await waitFor(() => expect(within(pageGroup()).getByText('Connected, read-only')).toBeInTheDocument());
    await settle();
    expect(pageSnap()).toBeNull();
  });

  it('shows the line and no show when the page opens already connected from long ago', async () => {
    reduceMotion(false);
    wire({ connections: [googleConnection('CONNECTED')] });
    render(<NativeWorkspace initial={answer({ sources: connectedSource })} locale="en" relationshipId="r-1" />);

    await screen.findByText('I can see our page now.');
    expect(within(pageGroup()).getByText('Connected, read-only')).toBeInTheDocument();
    expect(pageSnap()).toBeNull();
    expect(window.sessionStorage.getItem(celebratedKey)).toBeNull();
  });

  it('keeps reduced motion: the line shows at once and nothing snaps or bursts', async () => {
    reduceMotion(true);
    window.sessionStorage.setItem(connectingKey, '1');
    wire({ connections: [googleConnection('CONNECTED')] });
    render(<NativeWorkspace initial={answer({ sources: connectedSource })} locale="en" relationshipId="r-1" />);

    await screen.findByText('I can see our page now.');
    expect(within(pageGroup()).getByText('Connected, read-only')).toBeInTheDocument();
    expect(document.querySelector('.nt-pc.snap')).toBeNull();
    expect(document.querySelector('.nt-burst')).toBeNull();
  });

  it.each([
    ['hi', 'हमारा पेज', 'जुड़ा है, सिर्फ़ पढ़ने के लिए'],
    ['mr', 'आमचे पान', 'जोडले आहे, फक्त वाचण्यासाठी'],
  ])('says it in %s, from the same catalogue', (locale, label, line) => {
    render(
      <NativeWorkspace
        initial={answer(
          { sources: connectedSource },
          puzzle('0001', [piece('page', label, 'WAIT', { connectsVia: 'google' })])
        )}
        locale={locale}
        relationshipId="r-1"
      />
    );

    expect(within(pageGroup()).getByText(line)).toBeInTheDocument();
  });
});

describe('the status words of the catalogue', () => {
  it('has the connected piece line in English, Hindi and Marathi, in the shared-team voice', () => {
    const lines = (['en', 'hi', 'mr'] as const).map(
      (language) => connectionCopyCatalogues[language]?.pieceConnected ?? ''
    );
    for (const line of lines) expect(line.length).toBeGreaterThan(8);
    expect(new Set(lines).size).toBe(3);
    expect(lines[0]).toBe('Connected, read-only');
    expect(Object.keys(connectionCopyCatalogues.hi ?? {}).sort()).toEqual(
      Object.keys(connectionCopyCatalogues.en ?? {}).sort()
    );
    expect(Object.keys(connectionCopyCatalogues.mr ?? {}).sort()).toEqual(
      Object.keys(connectionCopyCatalogues.en ?? {}).sort()
    );
  });
});
