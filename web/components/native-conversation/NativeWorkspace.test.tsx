// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2, §6.4 (WC220-R060, WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import {
  currentPointTarget,
  publishConversationActivity,
  publishOutputDeclared,
  setPointTarget,
} from '@/lib/conversation-events';
import { type OutputsResponse, parseOutputsResponse } from '@/lib/native-conversation/outputs';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { NativeWorkspace, declarationFrom } from './NativeWorkspace';

// A second agent, with nothing of the first one's domain: the page must draw it from the declaration alone (T9-13).
const piece = (pieceId: string, categoryId: string, label: string, state: string, value = '') => ({
  pieceId,
  categoryId,
  label,
  needed: true,
  weight: 1,
  state,
  value,
  basis: null,
  sourceLine: '',
});

const puzzle = (overrides: Record<string, unknown> = {}, outputId = '0001'): OutputDeclaration => ({
  outputId,
  componentId: 'intake',
  componentKind: 'PUZZLE',
  kindVersion: 1,
  data: {
    phase: 'OPEN',
    categories: [
      { categoryId: 'matter', label: 'Our matter', optional: false, hueIndex: 1 },
      { categoryId: 'people', label: 'Our people', optional: false, hueIndex: 2 },
    ],
    pieces: [
      piece('kind', 'matter', 'Kind of matter', 'CONFIRMED', 'Tenancy dispute'),
      piece('court', 'matter', 'Court', 'ASKING'),
      piece('client', 'people', 'Client', 'SEEN', 'A landlord'),
      piece('other', 'people', 'Other side', 'WAIT'),
    ],
    links: [{ from: 'kind', to: 'court', reason: 'The matter points to a court' }],
    progress: { inPlace: 1, total: 4, neededDone: 1, neededOf: 4 },
    recent: { landed: [], found: [], completed: [] },
    ...overrides,
  },
});

const answer = (
  outputs: OutputDeclaration[],
  tabs: Record<string, string> = {},
  extra: Record<string, unknown> = {}
): OutputsResponse =>
  parseOutputsResponse({
    outputs,
    switchOn: true,
    tabs: { induct: 'OPEN', goals: 'OPEN', operations: 'LOCKED', ...tabs },
    ...extra,
  }) as OutputsResponse;

function reduceMotion(reduce: boolean) {
  window.matchMedia = ((query: string) => ({
    matches: reduce && query.includes('reduce'),
    media: query,
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
  })) as never;
}

beforeEach(() => {
  reduceMotion(true);
  global.fetch = jest.fn().mockResolvedValue({ ok: false } as Response);
  setPointTarget(null, 'cleared');
});

describe('NativeWorkspace tabs (T9-12)', () => {
  it('opens on the puzzle and exposes three keyboard-operable tabs with the server hints', () => {
    render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);

    const tabs = screen.getAllByRole('tab');
    expect(tabs.map((tab) => within(tab).getByText(/Get to know|Set our|Run and/).textContent)).toEqual([
      'Get to know our business',
      'Set our goals',
      'Run and improve',
    ]);
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
    expect(tabs[0]).toHaveAttribute('tabindex', '0');
    expect(tabs[1]).toHaveAttribute('tabindex', '-1');
    expect(within(tabs[2]).getByText('Opens when we are ready')).toBeInTheDocument();

    fireEvent.keyDown(tabs[0], { key: 'ArrowRight' });
    expect(screen.getAllByRole('tab')[1]).toHaveAttribute('aria-selected', 'true');
    fireEvent.keyDown(screen.getAllByRole('tab')[1], { key: 'End' });
    expect(screen.getAllByRole('tab')[2]).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel')).toHaveAttribute('aria-labelledby', 'nt-tab-operations');
  });

  it('lets the customer select Run and improve early and says what is missing, from the server facts', () => {
    render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);

    fireEvent.click(screen.getByRole('tab', { name: /Run and improve/ }));

    expect(screen.getByText('Our profile opens when it has what it needs')).toBeInTheDocument();
    expect(screen.getByText('Our basics confirmed and approved')).toBeInTheDocument();
    expect(screen.getByText('Our goals confirmed')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /Get to know/ }));
    expect(screen.getByRole('button', { name: /Kind of matter/ })).toBeInTheDocument();
  });

  it('opens Operation only when the server says READY, and waits honestly when no profile is declared', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle()], { induct: 'APPROVED', goals: 'CONFIRMED', operations: 'READY' })}
        locale="en"
        relationshipId="r-1"
      />
    );

    expect(within(screen.getByRole('tab', { name: /Run and improve/ })).getByText('Our profile')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /Run and improve/ }));
    expect(screen.getByText('We have what we need')).toBeInTheDocument();
  });

  it('points a hired relationship at the delivered operation workspace', () => {
    render(
      <NativeWorkspace
        hired
        initial={answer([puzzle()], { induct: 'APPROVED', goals: 'CONFIRMED', operations: 'READY' })}
        locale="en"
        relationshipId="r-1"
      />
    );

    fireEvent.click(screen.getByRole('tab', { name: /Run and improve/ }));
    expect(screen.getByRole('link', { name: 'Open our operation workspace' })).toHaveAttribute(
      'href',
      '/relationships/r-1'
    );
  });

  it('shows the goals the declaration carries, and an honest empty state when there is none', () => {
    const goals: OutputDeclaration = {
      outputId: '0002',
      componentId: 'goals',
      componentKind: 'PLAN_WITH_RANGE',
      kindVersion: 1,
      data: {
        goals: [
          {
            goalId: 'g1',
            text: 'Close the backlog',
            by: 'by March',
            fit: 'POSSIBLE',
            fitWord: 'Possible',
            needs: 'Our files',
            state: 'PROPOSED',
          },
        ],
      },
    };
    const { unmount } = render(
      <NativeWorkspace initial={answer([puzzle(), goals])} locale="en" relationshipId="r-1" />
    );
    fireEvent.click(screen.getByRole('tab', { name: /Set our goals/ }));
    expect(screen.getByText('Close the backlog')).toBeInTheDocument();
    expect(screen.getByText('Proposed · not locked')).toBeInTheDocument();
    expect(screen.getByText('Possible')).toBeInTheDocument();
    unmount();

    render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);
    fireEvent.click(screen.getByRole('tab', { name: /Set our goals/ }));
    expect(screen.getByText(/Tell me in the conversation/)).toBeInTheDocument();
  });
});

describe('the puzzle from a declaration (T9-13)', () => {
  it('draws the pieces of a second agent with no code of its own', () => {
    render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);

    for (const label of ['Kind of matter', 'Court', 'Client', 'Other side']) {
      expect(screen.getByRole('button', { name: new RegExp(label) })).toBeInTheDocument();
    }
    expect(screen.getByRole('button', { name: /Kind of matter.*In place.*Tenancy dispute/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Court.*Waiting on us/ })).toBeInTheDocument();
    expect(screen.getByRole('group', { name: /Our business puzzle/ })).toBeInTheDocument();
  });

  it('keeps the wide board where there is room and reflows the same pieces into fewer columns on a narrow screen', () => {
    const width = jest.spyOn(Element.prototype, 'clientWidth', 'get');
    const original = (globalThis as { ResizeObserver?: unknown }).ResizeObserver;
    (globalThis as { ResizeObserver?: unknown }).ResizeObserver = class {
      constructor(private readonly callback: () => void) {}
      observe() {
        this.callback();
      }
      disconnect() {}
    };
    try {
      width.mockReturnValue(800);
      const wide = render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);
      const wideBox = wide.container.querySelector('svg.nt-svg')?.getAttribute('viewBox');
      expect(wide.container.querySelector('svg.nt-svg.reflow')).toBeNull();
      wide.unmount();

      width.mockReturnValue(326);
      const narrow = render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);
      expect(narrow.container.querySelector('svg.nt-svg.reflow')?.getAttribute('viewBox')).toBe('0 0 360 304');
      expect(wideBox).not.toBe('0 0 360 304');
      for (const label of ['Kind of matter', 'Court', 'Client', 'Other side']) {
        expect(screen.getByRole('button', { name: new RegExp(label) })).toBeInTheDocument();
      }
    } finally {
      width.mockRestore();
      (globalThis as { ResizeObserver?: unknown }).ResizeObserver = original;
    }
  });

  it('draws the plain fallback, never a broken board, for a declaration the schema would refuse', () => {
    const broken: OutputDeclaration = {
      ...puzzle(),
      data: { phase: 'OPEN', categories: [], pieces: [{ pieceId: 'x', categoryId: 'nope', state: 'WAIT' }] },
      fallback: [{ type: 'TEXT', data: { text: 'Our matter is a tenancy dispute.' } }],
    };
    render(<NativeWorkspace initial={answer([broken])} locale="en" relationshipId="r-1" />);

    expect(screen.getByText('I could not draw this one, here it is in words')).toBeInTheDocument();
    expect(screen.getByText('Our matter is a tenancy dispute.')).toBeInTheDocument();
  });

  it('invites the first note when the puzzle has not been declared yet, and the button lands in the text box', async () => {
    const shell = document.createElement('div');
    shell.id = 'persistent-conversation';
    shell.innerHTML = '<div class="conversation-composer"><textarea aria-label="Message"></textarea></div>';
    document.body.appendChild(shell);
    const opened = jest.fn();
    window.addEventListener('waooaw:open-conversation', opened);
    try {
      render(<NativeWorkspace initial={answer([])} locale="en" relationshipId="r-1" />);
      expect(screen.getByRole('heading', { name: 'Let us start with our business' })).toBeInTheDocument();
      expect(screen.getByText(/I will draw our puzzle once we have started/)).toBeInTheDocument();

      fireEvent.click(screen.getByRole('button', { name: 'Tell me about our business' }));
      expect(opened).toHaveBeenCalled();
      await waitFor(() => expect(shell.querySelector('textarea')).toHaveFocus());
    } finally {
      window.removeEventListener('waooaw:open-conversation', opened);
      shell.remove();
    }
  });

  it('keeps the board clean while it is worked, and shows the understood line only once approved', () => {
    const worked = render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);
    expect(worked.container.querySelector('.nt-mark')).toBeNull();
    worked.unmount();
    const done = render(
      <NativeWorkspace initial={answer([puzzle({ phase: 'DONE' })])} locale="en" relationshipId="r-1" />
    );
    expect(done.container.querySelector('.nt-mark.done.front')).not.toBeNull();
  });

  it('shows the box cover before the first note, and asks the conversation to open from the keyboard', () => {
    const cover = puzzle({ phase: 'COVER', cover: { invitation: 'Please tell me about our matter.' } });
    const opened = jest.fn();
    window.addEventListener('waooaw:open-conversation', opened);
    render(<NativeWorkspace initial={answer([cover])} locale="en" relationshipId="r-1" />);

    const box = screen.getByRole('button', { name: /Our puzzle box/ });
    expect(screen.getByText('Please tell me about our matter.')).toBeInTheDocument();
    expect(box).toHaveAttribute('tabindex', '0');
    fireEvent.keyDown(box, { key: 'Enter' });
    expect(opened).toHaveBeenCalled();
    window.removeEventListener('waooaw:open-conversation', opened);
  });

  it('raises a pressed piece, attaches it to the next turn and offers no action button in the output', () => {
    render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);

    const court = screen.getByRole('button', { name: /Court/ });
    expect(court).toHaveAttribute('aria-pressed', 'false');
    fireEvent.keyDown(court, { key: ' ' });

    expect(screen.getByRole('button', { name: /Court/ })).toHaveAttribute('aria-pressed', 'true');
    expect(currentPointTarget()).toMatchObject({ outputId: '0001', targetId: 'court', label: 'Court' });
    expect(screen.getByText('Pointing at: Court')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /approve|confirm|submit|send/i })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Stop pointing' }));
    expect(currentPointTarget()).toBeNull();
  });
});

describe('a live update from the execution stream (T9-12)', () => {
  it('moves the puzzle without a reload and shows the completed category at once under reduced motion', () => {
    render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);
    expect(screen.getByRole('button', { name: /Court.*Waiting on us/ })).toBeInTheDocument();

    const next = puzzle(
      {
        pieces: [
          piece('kind', 'matter', 'Kind of matter', 'CONFIRMED', 'Tenancy dispute'),
          piece('court', 'matter', 'Court', 'CONFIRMED', 'The rent court'),
          piece('client', 'people', 'Client', 'SEEN', 'A landlord'),
          piece('other', 'people', 'Other side', 'WAIT'),
        ],
        recent: { landed: ['court'], found: [], completed: ['matter'] },
      },
      '0002'
    );
    act(() => publishOutputDeclared({ declaration: next, fallback: [] }));

    expect(screen.getByRole('button', { name: /Court.*In place.*The rent court/ })).toBeInTheDocument();
    expect(screen.getByText('✓ Our matter: complete')).toBeInTheDocument();
    expect(document.querySelector('.nt-card')).toBeNull();
    expect(document.querySelector('.nt-pc.fly, .nt-pc.snap')).toBeNull();
  });

  it('ignores an older declaration that arrives late and a payload that is not a declaration', () => {
    render(<NativeWorkspace initial={answer([puzzle({}, '0005')])} locale="en" relationshipId="r-1" />);

    act(() =>
      publishOutputDeclared({ declaration: puzzle({ pieces: [piece('kind', 'matter', 'Old', 'WAIT')] }, '0004') })
    );
    act(() => publishOutputDeclared('not a declaration'));

    expect(screen.getByRole('button', { name: /Kind of matter/ })).toBeInTheDocument();
    expect(declarationFrom('nope')).toBeNull();
    expect(declarationFrom({ declaration: puzzle() })?.outputId).toBe('0001');
    expect(declarationFrom(puzzle())?.outputId).toBe('0001');
  });

  it('shows the thinking brain between a sent message and the finished turn', () => {
    render(<NativeWorkspace initial={answer([puzzle()])} locale="en" relationshipId="r-1" />);
    expect(screen.queryByRole('status', { name: 'I am thinking' })).not.toBeInTheDocument();

    act(() => publishConversationActivity('sent'));
    expect(screen.getByRole('status', { name: 'I am thinking' })).toBeInTheDocument();

    act(() => publishConversationActivity('done'));
    expect(screen.queryByRole('status', { name: 'I am thinking' })).not.toBeInTheDocument();
  });
});

describe('reduced motion and languages', () => {
  it('draws the Hindi and Marathi tab names from the catalogue', () => {
    const { unmount } = render(<NativeWorkspace initial={answer([puzzle()])} locale="hi" relationshipId="r-1" />);
    expect(screen.getAllByRole('tab')).toHaveLength(3);
    expect(screen.getAllByRole('tab')[0]).not.toHaveTextContent('Get to know our business');
    unmount();
    render(<NativeWorkspace initial={answer([puzzle()])} locale="mr" relationshipId="r-1" />);
    expect(screen.getAllByRole('tab')[0]).not.toHaveTextContent('Get to know our business');
  });
});
