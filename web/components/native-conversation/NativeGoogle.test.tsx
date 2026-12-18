// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { navigateTo } from '@/components/connections/navigate';
import { requestConnectionOffer, publishConversationActivity, setPointTarget } from '@/lib/conversation-events';
import { type OutputsResponse, parseOutputsResponse } from '@/lib/native-conversation/outputs';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { NativeWorkspace } from './NativeWorkspace';

jest.mock('@/components/connections/navigate', () => ({
  ...jest.requireActual('@/components/connections/navigate'),
  navigateTo: jest.fn(),
}));

// An agent with nothing of any one domain: the invitation and the source lines must work from the declaration alone.
const piece = (pieceId: string, label: string, state: string, value = '') => ({
  pieceId,
  categoryId: 'matter',
  label,
  needed: true,
  weight: 1,
  state,
  value,
  basis: null,
  sourceLine: '',
});

const puzzle = (phase: 'COVER' | 'OPEN' = 'COVER'): OutputDeclaration => ({
  outputId: '0001',
  componentId: 'intake',
  componentKind: 'PUZZLE',
  kindVersion: 1,
  data: {
    phase,
    categories: [{ categoryId: 'matter', label: 'Our matter', optional: false, hueIndex: 1 }],
    pieces: [
      piece(
        'kind',
        'Kind of matter',
        phase === 'COVER' ? 'WAIT' : 'CONFIRMED',
        phase === 'COVER' ? '' : 'Tenancy dispute'
      ),
      piece('court', 'Court', 'WAIT'),
    ],
    links: [],
    progress: { inPlace: 0, total: 2, neededDone: 0, neededOf: 2 },
    recent: { landed: [], found: [], completed: [] },
  },
});

const answer = (extra: Record<string, unknown> = {}, phase: 'COVER' | 'OPEN' = 'COVER'): OutputsResponse =>
  parseOutputsResponse({
    outputs: [puzzle(phase)],
    switchOn: true,
    tabs: { induct: 'OPEN', goals: 'OPEN', operations: 'LOCKED' },
    ...extra,
  }) as OutputsResponse;

type Wire = {
  connections?: unknown;
  platforms?: unknown;
  start?: { status: number; body: unknown };
  outputs?: unknown;
};

const reply = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body }) as Response;

function wire(wiring: Wire = {}) {
  global.fetch = jest.fn(async (url: string | URL) => {
    const href = String(url);
    if (href === '/api/provider-connections')
      return wiring.connections === undefined ? reply(503, {}) : reply(200, wiring.connections);
    if (href === '/api/provider-connections/platforms')
      return wiring.platforms === undefined ? reply(503, {}) : reply(200, wiring.platforms);
    if (href === '/api/provider-connections/google/start')
      return reply(
        wiring.start?.status ?? 200,
        wiring.start?.body ?? {
          authorizationUrl: 'https://accounts.google.com/o/oauth2/v2/auth?state=s',
          expiresAt: '',
        }
      );
    if (href.endsWith('/workspace/outputs'))
      return wiring.outputs === undefined ? reply(503, {}) : reply(200, wiring.outputs);
    return reply(503, {});
  }) as unknown as typeof fetch;
}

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
const card = () => screen.queryByRole('heading', { name: 'Connect our Google page' });

function reduceMotion(reduce: boolean) {
  window.matchMedia = ((query: string) => ({
    matches: reduce && query.includes('reduce'),
    media: query,
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
  })) as never;
}

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  reduceMotion(true);
  setPointTarget(null, 'cleared');
  wire();
});

describe('the invitation to connect our Google page (R067)', () => {
  it('is offered in the first hello, in words that say what I will see, and that it is read-only', async () => {
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    expect(card()).toBeInTheDocument();
    const region = screen.getByRole('region', { name: 'Connect our Google page' });
    expect(region).toHaveTextContent('our own Google page');
    expect(region).toHaveTextContent('reviews and our replies, the calls, the direction requests and our posts');
    expect(region).toHaveTextContent('I only read. I post nothing and spend nothing, and we can disconnect any time.');
    expect(region).toHaveTextContent(
      'Connecting is our choice. Without it I only see what is public, and everything still works.'
    );
    expect(within(region).getByRole('button', { name: 'Connect our Google page' })).toBeEnabled();
    expect(within(region).getByRole('button', { name: 'Not now' })).toBeEnabled();
    await waitFor(() => expect(global.fetch).toHaveBeenCalledWith('/api/provider-connections', expect.anything()));
  });

  it('is a card in the board shell and never an action inside the output window (R013)', () => {
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    const window_ = screen.getByRole('tabpanel');
    expect(within(window_).queryByRole('button', { name: /Google|Not now/ })).not.toBeInTheDocument();
    expect(window_).not.toContainElement(screen.getByRole('region', { name: 'Connect our Google page' }));
    expect(
      screen.getByRole('region', { name: 'Connect our Google page' }).compareDocumentPosition(window_) &
        Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy();
  });

  it('is offered again in the goals tab, and only as a quiet line once the puzzle has begun and we are elsewhere', () => {
    render(<NativeWorkspace initial={answer({}, 'OPEN')} locale="en" relationshipId="r-1" />);

    expect(card()).not.toBeInTheDocument();
    expect(screen.getByText('I only see what is public.')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /Set our goals/ }));
    expect(card()).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /Run and improve/ }));
    expect(card()).not.toBeInTheDocument();
  });

  it('uses the delivered connect flow: asks the connections route to start Google read-only and goes to Google’s own screen', async () => {
    wire({
      start: {
        status: 200,
        body: {
          authorizationUrl: 'https://accounts.google.com/o/oauth2/v2/auth?state=abc',
          expiresAt: '2026-12-18T10:00:00Z',
        },
      },
    });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    fireEvent.click(screen.getByRole('button', { name: 'Connect our Google page' }));

    expect(screen.getByRole('button', { name: 'Opening Google…' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Not now' })).toBeDisabled();
    await waitFor(() =>
      expect(navigateTo).toHaveBeenCalledWith('https://accounts.google.com/o/oauth2/v2/auth?state=abc')
    );
    const post = jest
      .mocked(global.fetch)
      .mock.calls.find(([url]) => String(url) === '/api/provider-connections/google/start');
    expect(post?.[1]).toMatchObject({ method: 'POST' });
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({ scopeGroup: 'BUSINESS_PROFILE' });
  });

  it('never leaves for an address that is not a secure web address, and says what we carry on with', async () => {
    wire({ start: { status: 200, body: { authorizationUrl: 'javascript:alert(1)', expiresAt: '' } } });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    fireEvent.click(screen.getByRole('button', { name: 'Connect our Google page' }));

    expect(
      await screen.findByText(/We could not connect just now\. Nothing changed, and I carry on with what is public\./)
    ).toBeInTheDocument();
    expect(navigateTo).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Connect our Google page' })).toBeEnabled();
  });

  it('says plainly when connecting is not switched on, and everything carries on with what is public', async () => {
    wire({ start: { status: 404, body: { code: 'CONNECTION_NOT_FOUND' } } });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    fireEvent.click(screen.getByRole('button', { name: 'Connect our Google page' }));

    expect(
      await screen.findByText('Connecting is not switched on yet, so I carry on with what is public.')
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Our puzzle box/ })).toBeInTheDocument();
  });

  it('is skippable and never nags: “Not now” leaves one quiet line for the rest of the session, on every tab', () => {
    const { unmount } = render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    fireEvent.click(screen.getByRole('button', { name: 'Not now' }));

    expect(card()).not.toBeInTheDocument();
    expect(window.sessionStorage.getItem('waooaw:native:google-invitation-dismissed')).toBe('1');
    const quiet = screen.getByRole('region', { name: 'Connect our Google page, if we want to' });
    expect(quiet).toHaveTextContent('I only see what is public.');
    expect(within(quiet).getByRole('button', { name: 'Connect our Google page' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /Set our goals/ }));
    expect(card()).not.toBeInTheDocument();
    unmount();

    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    expect(card()).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /Set our goals/ }));
    expect(card()).not.toBeInTheDocument();
    expect(screen.getByText('I only see what is public.')).toBeInTheDocument();
  });

  it('is still reachable from the quiet link, and a new session may invite once more', async () => {
    wire({ start: { status: 200, body: { authorizationUrl: 'https://accounts.google.com/auth', expiresAt: '' } } });
    const { unmount } = render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }));

    fireEvent.click(screen.getByRole('button', { name: 'Connect our Google page' }));
    await waitFor(() => expect(navigateTo).toHaveBeenCalledWith('https://accounts.google.com/auth'));
    unmount();

    window.sessionStorage.clear();
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    expect(card()).toBeInTheDocument();
  });

  it('shows the card in full when we ask for it in the conversation, wherever we are', () => {
    render(<NativeWorkspace initial={answer({}, 'OPEN')} locale="en" relationshipId="r-1" />);
    expect(card()).not.toBeInTheDocument();

    act(() => requestConnectionOffer('GOOGLE'));

    expect(card()).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }));
    expect(card()).not.toBeInTheDocument();
  });

  it('offers nothing when the platform says plainly that Google is not offered, and the trial is whole without it', async () => {
    wire({
      platforms: [
        {
          platform: 'google',
          displayName: 'Google',
          connectRoute: 'google',
          offered: false,
          configured: false,
          capabilities: [],
        },
      ],
    });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    await waitFor(() => expect(card()).not.toBeInTheDocument());
    expect(screen.queryByRole('button', { name: 'Connect our Google page' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Our puzzle box/ })).toBeInTheDocument();
  });

  it('is not shown once the trial has become a hire', () => {
    render(<NativeWorkspace hired initial={answer({}, 'OPEN')} locale="en" relationshipId="r-1" />);

    expect(card()).not.toBeInTheDocument();
    expect(screen.queryByText('I only see what is public.')).not.toBeInTheDocument();
  });

  it('keeps the whole workspace working with no connection at all: every tab opens and says what I can and cannot see', () => {
    render(<NativeWorkspace initial={answer({}, 'OPEN')} locale="en" relationshipId="r-1" />);

    expect(screen.getByRole('button', { name: /Kind of matter/ })).toBeInTheDocument();
    expect(screen.getByText('I only see what is public.')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /Set our goals/ }));
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Our goals');
    fireEvent.click(screen.getByRole('tab', { name: /Run and improve/ }));
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Our profile opens when it has what it needs');
  });

  it('is written for the keyboard and the screen reader: real buttons, a labelled region, a visible state and no motion', () => {
    reduceMotion(false);
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    const region = screen.getByRole('region', { name: 'Connect our Google page' });
    for (const button of within(region).getAllByRole('button')) {
      expect(button.tagName).toBe('BUTTON');
      expect(button).toHaveAttribute('type', 'button');
    }
    expect(region.querySelector('[class*="anim"], [style*="animation"], [style*="transition"]')).toBeNull();
    expect(region.textContent).not.toMatch(/\byou(?:r|rs|rself)?\b/i);
  });

  it.each([
    ['hi', 'हमारा Google पेज जोड़ें', 'अभी नहीं'],
    ['mr', 'आमचे Google पान जोडा', 'आत्ता नको'],
  ])('is offered in %s, in the same shared-team voice', (locale, title, skip) => {
    render(<NativeWorkspace initial={answer()} locale={locale} relationshipId="r-1" />);

    expect(screen.getByRole('heading', { name: title })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: skip })).toBeInTheDocument();
  });
});

describe('the connected state (R067)', () => {
  it('says so on return, read-only, in the agent’s own line, and lists it in what I can see now', async () => {
    wire({ connections: [googleConnection('CONNECTED')] });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    expect(await screen.findByText('I can see our page now.')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What I can see now' })).toBeInTheDocument();
    expect(
      within(screen.getByRole('list', { name: 'What I can see now, source by source' })).getByText(
        'Our Google page: connected, read-only'
      )
    ).toBeInTheDocument();
    expect(card()).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Connect our Google page' })).not.toBeInTheDocument();
    expect(screen.queryByText('I only see what is public.')).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'See or disconnect' })).toHaveAttribute('href', '/connections');
  });

  it('shows the same in the goals tab', async () => {
    wire({ connections: [googleConnection('EXPIRING')] });
    render(<NativeWorkspace initial={answer({}, 'OPEN')} locale="en" relationshipId="r-1" />);

    await screen.findByText('I can see our page now.');
    fireEvent.click(screen.getByRole('tab', { name: /Set our goals/ }));
    expect(screen.getByText('I can see our page now.')).toBeInTheDocument();
    expect(screen.getByText('Our Google page: connected, read-only')).toBeInTheDocument();
  });

  it('does not count a revoked connection, and asks to reconnect one that needs repair, saying what I see meanwhile', async () => {
    wire({ connections: [googleConnection('REVOKED')] });
    const first = render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    expect(card()).toBeInTheDocument();
    expect(screen.queryByText('I can see our page now.')).not.toBeInTheDocument();
    first.unmount();

    wire({ connections: [googleConnection('NEEDS_REPAIR')] });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    expect(
      await screen.findByText('Our Google connection needs to be reconnected. Until then I only see what is public.')
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Connect our Google page' })).toBeEnabled();
  });

  it('reads the connection again when we come back to the page from Google’s screen', async () => {
    wire({ connections: [] });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    expect(screen.queryByText('I can see our page now.')).not.toBeInTheDocument();

    wire({ connections: [googleConnection('CONNECTED')] });
    act(() => {
      window.dispatchEvent(new Event('focus'));
    });

    expect(await screen.findByText('I can see our page now.')).toBeInTheDocument();
  });
});

describe('the read status of each source (R067)', () => {
  const sources = [
    { sourceId: 'own-site', label: 'Our site', state: 'READ', asOf: '2026-12-18T09:00:00Z' },
    { sourceId: 'nearby', label: 'Nearby firms', state: 'READING', asOf: '' },
    { sourceId: 'closed', label: 'Our registry page', state: 'BLOCKED', asOf: '' },
    { sourceId: 'later', label: 'Our directory page', state: 'NOT_READ', asOf: '' },
  ];

  it('draws one plain line for each source, in the declaration’s own words, from the sources the server sent', () => {
    render(<NativeWorkspace initial={answer({ sources })} locale="en" relationshipId="r-1" />);

    const list = screen.getByRole('list', { name: 'What I can see now, source by source' });
    const lines = within(list)
      .getAllByRole('listitem')
      .map((item) => item.textContent);
    expect(lines[0]).toMatch(/^Our site: read · as of .*2026$/);
    expect(lines.slice(1)).toEqual([
      'Nearby firms: reading…',
      'Our registry page: I could not read that page',
      'Our directory page: not read yet',
    ]);
  });

  it('shows nothing of its own when the server sends no sources', () => {
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);

    expect(screen.queryByRole('heading', { name: 'What I can see now' })).not.toBeInTheDocument();
    expect(screen.queryByRole('list', { name: /source by source/ })).not.toBeInTheDocument();
  });

  it('reads sources tolerantly: a source with no label or an unknown state is left out and never guessed', () => {
    render(
      <NativeWorkspace
        initial={answer({
          sources: [
            { sourceId: 'a', label: 'Our site', state: 'read' },
            { sourceId: 'b', label: '', state: 'READ' },
            { sourceId: 'c', label: 'Something odd', state: 'EXPLODED' },
            'not a source',
            { label: 'No id', state: 'NOT_READ' },
          ],
        })}
        locale="en"
        relationshipId="r-1"
      />
    );

    const items = within(screen.getByRole('list', { name: /source by source/ })).getAllByRole('listitem');
    expect(items.map((item) => item.textContent)).toEqual(['Our site: read', 'No id: not read yet']);
  });

  it('draws the sources a declaration carries when the answer has none of its own', () => {
    const declared = puzzle();
    declared.data = { ...declared.data, sources: [{ sourceId: 's', label: 'Our site', state: 'READ' }] };
    render(
      <NativeWorkspace
        initial={parseOutputsResponse({ outputs: [declared], switchOn: true, tabs: {} }) as OutputsResponse}
        locale="en"
        relationshipId="r-1"
      />
    );

    expect(screen.getByText('Our site: read')).toBeInTheDocument();
  });

  it('is the same list in the goals tab, with no action in it', () => {
    render(<NativeWorkspace initial={answer({ sources })} locale="en" relationshipId="r-1" />);

    fireEvent.click(screen.getByRole('tab', { name: /Set our goals/ }));
    const list = screen.getByRole('list', { name: 'What I can see now, source by source' });
    expect(within(list).queryByRole('button')).not.toBeInTheDocument();
    expect(within(list).queryByRole('link')).not.toBeInTheDocument();
  });

  it('is updated from the next answer of the server', async () => {
    wire({
      outputs: {
        outputs: [puzzle()],
        switchOn: true,
        tabs: { induct: 'OPEN', goals: 'OPEN', operations: 'LOCKED' },
        sources: [{ sourceId: 'own-site', label: 'Our site', state: 'READ' }],
      },
    });
    render(<NativeWorkspace initial={answer()} locale="en" relationshipId="r-1" />);
    expect(screen.queryByText('Our site: read')).not.toBeInTheDocument();

    act(() => publishConversationActivity('done'));

    expect(await screen.findByText('Our site: read')).toBeInTheDocument();
  });

  it('does not repeat our Google page when the server already lists it as connected', async () => {
    wire({ connections: [googleConnection('CONNECTED')] });
    render(
      <NativeWorkspace
        initial={answer({ sources: [{ sourceId: 'g', label: 'Our Google page', state: 'CONNECTED' }] })}
        locale="en"
        relationshipId="r-1"
      />
    );

    await screen.findByText('I can see our page now.');
    expect(screen.getAllByText(/Our Google page/)).toHaveLength(1);
    expect(screen.getByText('Our Google page: connected')).toBeInTheDocument();
  });

  it.each([
    ['hi', 'हमारी साइट: पढ़ लिया'],
    ['mr', 'आमची साइट: वाचले'],
  ])('says each state in %s', (locale, line) => {
    render(
      <NativeWorkspace
        initial={answer({
          sources: [{ sourceId: 's', label: locale === 'hi' ? 'हमारी साइट' : 'आमची साइट', state: 'READ' }],
        })}
        locale={locale}
        relationshipId="r-1"
      />
    );

    expect(screen.getByText(line)).toBeInTheDocument();
  });
});
