// covers S07 BP05-01, BP05-02, BP05-03, BP05-04, BP05-08, D07-03..07, D07-04, D07-06, J02-01, J02-04, J02-05, R04-03, M02-A04-03, AR-05-02, ADD-02, ADD-03, ADD-31, M02-A02-02;
// S01 BP03-02; S15 M02-A08-03, M07-A10-01, M07-A10-02, M07-A10-03, M07-A11-02
// S04 D06-01..04, M02-A06-01, J03-05, P02-A02-02, P02-A03-01, P02-A03-02, P02-A03-04, AR-02-02, ADD-39, ADD-40
// covers S14 (explicit) M06-A02-01, M06-A02-02, M06-A05-01, M06-A05-02, M06-A06-02, P05-A01-04
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { currentPointTarget, setPointTarget } from '@/lib/conversation-events';
import { experienceCopy } from '@/lib/experience/copy';
import { inductionCopy } from '@/lib/experience/induction/copy';
import { parseContinuity } from '@/lib/native-conversation/continuity';
import { nativeCopy } from '@/lib/native-conversation/copy';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { ContinuityPanel } from './ContinuityPanel';
import { InductionStage } from './InductionStage';
import { InductionWelcome } from './InductionWelcome';

jest.mock('@/components/native-conversation/PuzzleBoard', () => ({
  PuzzleBoard: ({
    data,
    onPoint,
    onClear,
  }: {
    data: { pieces: { pieceId: string; label: string }[] };
    onPoint: (p: unknown) => void;
    onClear: () => void;
  }) => (
    <div data-testid="board">
      {data.pieces.map((piece) => (
        <button key={piece.pieceId} onClick={() => onPoint(piece)} type="button">
          board {piece.label}
        </button>
      ))}
      <button onClick={onClear} type="button">
        board clear
      </button>
    </div>
  ),
}));

const { copy } = inductionCopy('en');
const xp = experienceCopy('en').copy;
const native = nativeCopy('en');

const puzzle = (outputId = '0001', state = 'SEEN'): OutputDeclaration => ({
  outputId,
  componentId: 'intake',
  componentKind: 'PUZZLE',
  kindVersion: 1,
  data: {
    phase: 'OPEN',
    categories: [{ categoryId: 'a', label: 'Alpha group', optional: false, hueIndex: 1 }],
    pieces: [
      {
        pieceId: 'p1',
        categoryId: 'a',
        label: 'First label',
        needed: true,
        weight: 1,
        state,
        value: 'v',
        sourceLine: 'your note',
      },
      {
        pieceId: 'p2',
        categoryId: 'a',
        label: 'Second label',
        needed: false,
        weight: 1,
        state: 'CONFIRMED',
        value: '',
      },
    ],
    progress: { inPlace: 1, total: 2, neededDone: 0, neededOf: 1 },
  },
});
const none = { landed: [] as string[], found: [] as string[], completed: [] as string[] };

afterEach(() => setPointTarget(null, 'cleared'));

describe('InductionStage', () => {
  it('lists every tile in declaration order with purpose and status for assistive technology (BP05-01, BP05-02, ADD-02, ADD-31)', () => {
    render(<InductionStage copy={native} declaration={puzzle()} live={null} thinking={false} xcopy={copy} />);
    const list = screen.getByRole('region', { name: copy.tilesLabel });
    const buttons = within(list).getAllByRole('button');
    expect(buttons.map((button) => button.textContent)).toEqual(['First label', 'Second label']);
    expect(within(list).getByText(/Part of Alpha group, and I need it/)).toBeInTheDocument();
    expect(within(list).getByText(/Please check: this is not settled yet/)).toBeInTheDocument();
    expect(within(list).getByText(/Optional\. What it is for/)).toBeInTheDocument();
  });

  it('chooses exactly one tile as a versioned subject and releases it again (J02-01, M02-A02-02)', () => {
    const onSelect = jest.fn();
    render(
      <InductionStage
        copy={native}
        declaration={puzzle('0007')}
        live={null}
        onSelect={onSelect}
        thinking={false}
        xcopy={copy}
      />
    );
    fireEvent.click(screen.getByRole('button', { name: /^First label\. / }));
    expect(onSelect).toHaveBeenLastCalledWith(
      expect.objectContaining({ pieceId: 'p1', subject: { subjectId: 'p1', subjectVersion: '0007' } })
    );
    expect(currentPointTarget()).toMatchObject({ targetId: 'p1', outputId: '0007' });
    expect(screen.getByRole('status', { name: copy.statusRegion })).toHaveTextContent(
      'I am listening about First label.'
    );
    fireEvent.click(screen.getByRole('button', { name: 'board First label' }));
    expect(onSelect).toHaveBeenLastCalledWith(null);
    expect(currentPointTarget()).toBeNull();
  });

  it('says the same as the animation in words: processing, and no celebration for a clarification (BP05-04, BP05-08, R04-03)', () => {
    const { rerender } = render(
      <InductionStage copy={native} declaration={puzzle()} live={null} thinking xcopy={copy} />
    );
    expect(screen.getByRole('status', { name: copy.statusRegion })).toHaveTextContent(copy.statusProcessing);
    rerender(
      <InductionStage
        copy={native}
        declaration={puzzle()}
        live={{ seq: 0, recent: none, becameDone: false }}
        thinking={false}
        xcopy={copy}
      />
    );
    expect(screen.getByRole('status', { name: copy.statusRegion })).toBeEmptyDOMElement();
  });

  it('speaks an accepted contribution once and a reload not at all (D07-05..07, J02-04, J02-05)', () => {
    const live = { seq: 1, recent: { ...none, landed: ['p1'], completed: ['a'] }, becameDone: false };
    const { rerender } = render(
      <InductionStage copy={native} declaration={puzzle()} live={null} thinking={false} xcopy={copy} />
    );
    rerender(
      <InductionStage
        copy={native}
        declaration={puzzle('0002', 'CONFIRMED')}
        live={live}
        thinking={false}
        xcopy={copy}
      />
    );
    const status = screen.getByRole('status', { name: copy.statusRegion });
    expect(status).toHaveTextContent(copy.statusEnlightenment);
    expect(status).toHaveTextContent(copy.statusGracefulFit);
    expect(status).toHaveTextContent(copy.statusCelebration);
    const reloaded = render(
      <InductionStage
        copy={native}
        declaration={puzzle('0002', 'CONFIRMED')}
        live={live}
        thinking={false}
        xcopy={copy}
      />
    );
    expect(within(reloaded.container).getByRole('status', { name: copy.statusRegion })).toBeEmptyDOMElement();
  });

  it('follows the dock: releasing the pointing releases the tile, and the same tile moves to a newer version (J02-03)', () => {
    const onSelect = jest.fn();
    const { rerender } = render(
      <InductionStage
        copy={native}
        declaration={puzzle('0001')}
        live={null}
        onSelect={onSelect}
        thinking={false}
        xcopy={copy}
      />
    );
    fireEvent.click(screen.getByRole('button', { name: /^First label\. / }));
    rerender(
      <InductionStage
        copy={native}
        declaration={puzzle('0002', 'CONFIRMED')}
        live={null}
        onSelect={onSelect}
        thinking={false}
        xcopy={copy}
      />
    );
    expect(onSelect).toHaveBeenLastCalledWith(
      expect.objectContaining({ subject: { subjectId: 'p1', subjectVersion: '0002' }, state: 'CONFIRMED' })
    );
    act(() => setPointTarget(null, 'cleared'));
    expect(onSelect).toHaveBeenLastCalledWith(null);
  });

  it('draws an unreadable declaration as plain words, not a board', () => {
    render(
      <InductionStage copy={native} declaration={{ ...puzzle(), data: {} }} live={null} thinking={false} xcopy={copy} />
    );
    expect(screen.getByText(copy.tilesNone)).toBeInTheDocument();
  });
});

describe('InductionWelcome', () => {
  const storage = () => {
    const store = new Map<string, string>();
    return { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
  };

  it('thanks, shows excitement and speaks of our business, once (D06-01..04, M02-A06-01, J03-05)', () => {
    const memory = storage();
    const first = render(
      <InductionWelcome copy={copy} employed relationshipId="r1" storage={memory} timing="DURING" />
    );
    expect(screen.getByRole('region', { name: copy.welcomeTitle })).toHaveTextContent(/excited/i);
    expect(screen.getByText(copy.welcomeNextDuring)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: copy.welcomeDismiss }));
    expect(screen.queryByRole('region')).toBeNull();
    first.unmount();
    render(<InductionWelcome copy={copy} employed relationshipId="r1" storage={memory} timing="DURING" />);
    expect(screen.queryByRole('region')).toBeNull();
  });

  it('is not shown for free profiling or a trial', () => {
    render(<InductionWelcome copy={copy} employed={false} relationshipId="r2" storage={storage()} timing="BEFORE" />);
    expect(screen.queryByRole('region')).toBeNull();
  });
});

describe('ContinuityPanel', () => {
  const linked = parseContinuity({
    switchOn: true,
    trialHire: true,
    link: { kind: 'TRIAL_CONVERSION', linkedAt: '2026-12-01T00:00:00Z', sourceTrialId: 't', trialRelationshipId: 'rt' },
    carried: [
      { kind: 'FACT', ref: 'business_name:STATED:ev', sourceTrialId: 't' },
      { kind: 'PREVIEW', ref: 'pv1', sourceTrialId: 't' },
    ],
    pieces: [{ kind: 'PUZZLE', outputId: '0004', declaredAt: 'x', sourceTrialId: 't', sourceRelationshipId: 'rt' }],
  });
  const panel = (over: Partial<Parameters<typeof ContinuityPanel>[0]> = {}) =>
    render(<ContinuityPanel continuity={linked} copy={copy} locale="en" pieces={null} xpCopy={xp} {...over} />);

  it('shows carried facts with provenance, previews as kept and only what was carried (AR-02-02, P02-A02-01)', () => {
    panel();
    expect(screen.getByText(/Business name · You told me/)).toBeInTheDocument();
    expect(screen.queryByText(/ev$/)).toBeNull();
    expect(screen.getByText(copy.continuityNotAskedAgain)).toBeInTheDocument();
    expect(screen.getByText(copy.continuityOnlyCarried)).toBeInTheDocument();
  });

  it('shows a piece it cannot read as unavailable with a way to check again, never as done (P02-A03-01, P02-A03-02, P02-A03-04, ADD-40)', () => {
    const onRefresh = jest.fn();
    panel({ onRefresh });
    expect(screen.getByText(copy.pieceUnavailable, { exact: false })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: copy.pieceRefresh }));
    expect(onRefresh).toHaveBeenCalled();
  });

  it('draws a piece it could read through the declaration renderer, flagging a newer version', () => {
    panel({
      pieces: [
        {
          piece: linked.pieces[0],
          availability: 'AVAILABLE',
          newer: true,
          declaration: {
            outputId: '0009',
            componentId: 't',
            componentKind: 'TEXT',
            kindVersion: 1,
            title: { text: 'Trial note' },
            data: { text: 'Hello from the trial' },
          },
        },
      ],
    });
    expect(screen.getByText('Hello from the trial')).toBeInTheDocument();
    expect(screen.getByText(copy.pieceNewer)).toBeInTheDocument();
  });

  it('shows the carried timeline when read and as unavailable, never done, when not (S04 timeline)', () => {
    const story = {
      title: '',
      lines: [{ kind: 'DID', text: 'We looked at your local search.', evidenceRef: 'e' }],
      next: [],
      limits: [],
      sources: [],
      waiting: false,
    };
    const { rerender } = panel({ timeline: story });
    expect(screen.getByText('We looked at your local search.')).toBeInTheDocument();
    rerender(<ContinuityPanel continuity={linked} copy={copy} locale="en" pieces={null} timeline={null} xpCopy={xp} />);
    expect(screen.getByText(copy.timelineUnavailable, { exact: false })).toBeInTheDocument();
  });

  it('is truthful while reading, when unreadable and when there is no trial', () => {
    const { rerender } = panel({ continuity: null });
    expect(screen.getByText(copy.pieceChecking)).toBeInTheDocument();
    rerender(
      <ContinuityPanel
        continuity={parseContinuity({ switchOn: false })}
        copy={copy}
        locale="en"
        pieces={null}
        xpCopy={xp}
      />
    );
    expect(screen.getByTestId('xi-continuity-unavailable')).toHaveTextContent(copy.continuityUnavailable);
    rerender(
      <ContinuityPanel
        continuity={parseContinuity({ switchOn: true, trialHire: false })}
        copy={copy}
        locale="en"
        pieces={null}
        xpCopy={xp}
      />
    );
    expect(screen.getByText(copy.continuityNone)).toBeInTheDocument();
  });

  it('M02-A05-04 keeps a pointed subject only through the carried lineage, and never claims one outside it', () => {
    const point = { outputId: '0004', label: 'Pieces tile' };
    const piece = linked.pieces[0];
    const text = (state: 'AVAILABLE' | 'UNKNOWN_INTERIM', newer: boolean) =>
      panel({
        pointed: point,
        pieces: [{ piece, availability: state, newer, declaration: null }],
      });
    const first = text('AVAILABLE', false);
    expect(first.container.querySelector('[data-lineage="AVAILABLE"]')).toHaveTextContent(
      'You were pointing at “Pieces tile” in our business profile pieces. It is still here'
    );
    first.unmount();
    const second = text('AVAILABLE', true);
    expect(second.container.querySelector('[data-lineage="NEWER"]')).not.toBeNull();
    second.unmount();
    const third = text('UNKNOWN_INTERIM', false);
    expect(third.container.querySelector('[data-lineage="UNAVAILABLE"]')).not.toBeNull();
    third.unmount();
    const outside = panel({ pointed: { outputId: '9999', label: 'Other' } });
    expect(outside.container.querySelector('[data-lineage]')).toBeNull();
  });
});
