// covers S04 M02-A05-01..04, M02-A05-02, M02-A06-01..02, M03-A06-02, D03-02..05, D03-03, D03-04, D03-05, D06-01..04, R01-01..04, R01-02, R01-03, J03-03, J03-04, P02-A02-01..04, P02-A02-03, P02-A02-04, P02-A03-01..04, AR-02-01, AR-02-02, ADD-39, ADD-40;
// S07 M02-A02-02, M02-A03-01, M02-A04-02..03, AR-04-01, AR-04-02, R04-02, D07-02..07, D07-06, BP05-01..08, BP05-05, BP05-07, AR-05-01, R04-01..03, J02-01..05, AR-04, AR-05, ADD-02, ADD-03
// covers S14 (explicit) M06-A02-01, M06-A02-02, M06-A05-01, M06-A05-02, M06-A06-02, P05-A01-04, AR-09-03, J10-03, R05-01
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { parseContinuity } from '@/lib/native-conversation/continuity';
import { inductionCopy } from './copy';
import {
  hireTiming,
  isEmployed,
  loadTrialPieces,
  loadTrialTimeline,
  markWelcomeSeen,
  mayAskAgain,
  readFact,
  welcomeDue,
  welcomeSeen,
} from './continuity';
import {
  acceptedModes,
  currentMode,
  followSelection,
  pointOf,
  selectTile,
  takeLiveOnce,
  tileEnvelopeContext,
  tileGroups,
} from './tiles';
import { readPuzzle } from '@/lib/puzzle/declaration';

const { copy } = inductionCopy('en');

const puzzle = (outputId = '0001', state = 'SEEN'): OutputDeclaration => ({
  outputId,
  componentId: 'intake',
  componentKind: 'PUZZLE',
  kindVersion: 1,
  data: {
    phase: 'OPEN',
    categories: [
      { categoryId: 'z', label: 'Zebra group', optional: false, hueIndex: 1 },
      { categoryId: 'a', label: 'Alpha group', optional: false, hueIndex: 2 },
    ],
    pieces: [
      {
        pieceId: 'p2',
        categoryId: 'z',
        label: 'Second label',
        needed: true,
        weight: 1,
        state,
        value: 'x',
        sourceLine: 'your note',
      },
      { pieceId: 'p1', categoryId: 'a', label: 'First label', needed: false, weight: 1, state: 'CONFIRMED', value: '' },
    ],
    progress: { inPlace: 1, total: 2, neededDone: 0, neededOf: 1 },
  },
});

describe('jigsaw facts (S07)', () => {
  it('keeps the declaration order and labels, and counts only confirmed tiles as done (ADD-02, ADD-03)', () => {
    const groups = tileGroups(readPuzzle(puzzle()) as NonNullable<ReturnType<typeof readPuzzle>>);
    expect(groups.map((group) => group.label)).toEqual(['Zebra group', 'Alpha group']);
    expect(groups[0].tiles[0]).toMatchObject({
      label: 'Second label',
      review: true,
      done: false,
      statusKey: 'stateSeen',
    });
    expect(groups[1].tiles[0]).toMatchObject({ done: true, needed: false });
    expect(groups.map((group) => group.done)).toEqual([0, 1]);
  });

  it('selects exactly one tile as a versioned subject, context only, never a skill (M02-A02-02, J02-01)', () => {
    const selection = selectTile(puzzle('0007'), 'p2') as NonNullable<ReturnType<typeof selectTile>>;
    expect(selection.subject).toEqual({ subjectId: 'p2', subjectVersion: '0007' });
    expect(pointOf(selection)).toMatchObject({ outputId: '0007', targetId: 'p2', state: 'SEEN' });
    expect(tileEnvelopeContext(selection, 'INDUCTION')).toEqual({
      subject: selection.subject,
      contextKey: 'INDUCTION',
    });
    expect(JSON.stringify(tileEnvelopeContext(selection))).not.toMatch(/skill/i);
    expect(selectTile(puzzle(), 'nope')).toBeNull();
  });

  it('follows the same tile into a newer declaration, ignores an older one and releases a tile that is gone', () => {
    const selection = selectTile(puzzle('0001'), 'p2') as NonNullable<ReturnType<typeof selectTile>>;
    expect(followSelection(selection, puzzle('0002', 'CONFIRMED'))?.subject.subjectVersion).toBe('0002');
    expect(followSelection(selection, puzzle('0000'))).toBe(selection);
    const gone = puzzle('0003');
    (gone.data.pieces as unknown[]).shift();
    expect(followSelection(selection, gone)).toBeNull();
  });

  it('celebrates only an accepted contribution and only once (D07-07, AR-04, AR-05, J02-04, J02-05)', () => {
    const recent = { landed: [], found: [], completed: [] };
    expect(acceptedModes({ seq: 1, recent, becameDone: false })).toEqual([]);
    expect(acceptedModes({ seq: 1, recent: { ...recent, found: ['p1'] }, becameDone: false })).toEqual([]);
    expect(acceptedModes({ seq: 2, recent: { ...recent, landed: ['p2'] }, becameDone: false })).toEqual([
      'enlightenment',
      'gracefulFit',
    ]);
    expect(
      acceptedModes({ seq: 3, recent: { ...recent, landed: ['p2'], completed: ['z'] }, becameDone: false })
    ).toContain('celebration');
    expect(acceptedModes({ seq: 4, recent: { ...recent, landed: ['p2'] }, becameDone: true })).toContain(
      'celebrationAll'
    );
    const handled = { current: 2 };
    const fact = { seq: 3, recent: { ...recent, landed: ['p2'] }, becameDone: false };
    expect(takeLiveOnce(handled, fact)).toBe(fact);
    expect(takeLiveOnce(handled, fact)).toBeNull();
    expect(takeLiveOnce(handled, null)).toBeNull();
  });

  it('names attentive, clarifying and processing without completing anything (BP05-03, BP05-04, M02-A03-01)', () => {
    const tile = (kind: 'seen' | 'ask' | 'ok') => ({ kind }) as never;
    expect(currentMode({ selected: tile('seen'), pending: false, accepted: [] })).toBe('attentive');
    expect(currentMode({ selected: tile('ask'), pending: false, accepted: [] })).toBe('clarifying');
    expect(currentMode({ selected: tile('seen'), pending: true, accepted: [] })).toBe('processing');
    expect(currentMode({ selected: null, pending: false, accepted: [] })).toBe('idle');
  });
});

describe('clarification (S07)', () => {
  it('a clarification leaves the tile open and celebrates nothing (AR-04-01, AR-04-02, R04-02)', () => {
    const groups = tileGroups(readPuzzle(puzzle('0001', 'ASKING')) as NonNullable<ReturnType<typeof readPuzzle>>);
    expect(groups[0].tiles[0]).toMatchObject({ kind: 'ask', done: false });
    expect(groups[0].done).toBe(0);
    expect(acceptedModes({ seq: 1, recent: { landed: [], found: [], completed: [] }, becameDone: false })).toEqual([]);
  });
});

describe('continuity (S04)', () => {
  const linked = {
    switchOn: true,
    trialHire: true,
    link: {
      kind: 'TRIAL_CONVERSION',
      linkedAt: '2026-12-01T00:00:00Z',
      sourceTrialId: 't1',
      trialRelationshipId: 'r-trial',
    },
    carried: [{ kind: 'FACT', ref: 'business_name:STATED:ev9', sourceTrialId: 't1' }],
    pieces: [
      { kind: 'PROFILE', outputId: '0005', declaredAt: 'x', sourceTrialId: 't1', sourceRelationshipId: 'r-trial' },
      { kind: 'PUZZLE', outputId: '0004', declaredAt: 'x', sourceTrialId: 't1', sourceRelationshipId: 'r-trial' },
    ],
  };
  const outputs = (declarations: OutputDeclaration[]) => ({ switchOn: true, outputs: declarations, tabs: {} });

  it('reads the facts with their provenance and hides the evidence reference (AR-02-01, P02-A02-01)', () => {
    expect(readFact({ kind: 'FACT', ref: 'business_name:STATED:ev9', sourceTrialId: 't1' })).toEqual({
      name: 'Business name',
      provenance: 'STATED',
    });
    expect(readFact({ kind: 'FACT', ref: 'city:GUESS:e', sourceTrialId: 't' }).provenance).toBe('OTHER');
  });

  it('reads the trial pieces from the trial relationship and shows a piece it cannot read as unavailable (L2, P02-A03-01, P02-A03-04)', async () => {
    const continuity = parseContinuity(linked);
    const profile = { ...puzzle('0005'), componentId: 'profile', componentKind: 'PROFILE' };
    const fetcher = jest.fn().mockResolvedValue({ ok: true, json: async () => outputs([puzzle('0009'), profile]) });
    const reads = await loadTrialPieces(continuity, fetcher);
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(fetcher.mock.calls[0][0]).toBe('/api/relationships/r-trial/workspace/outputs');
    expect(reads.find((read) => read.piece.kind === 'PROFILE')).toMatchObject({
      availability: 'AVAILABLE',
      newer: false,
    });
    expect(reads.find((read) => read.piece.kind === 'PUZZLE')).toMatchObject({
      availability: 'AVAILABLE',
      newer: true,
    });
  });

  it('never counts an unreadable, foreign, expired or erased trial scope as available (ADD-40, P02-A03-03)', async () => {
    const continuity = parseContinuity(linked);
    for (const fetcher of [
      jest.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) }),
      jest.fn().mockRejectedValue(new Error('down')),
      jest.fn().mockResolvedValue({ ok: true, json: async () => ({ switchOn: false, outputs: [] }) }),
    ]) {
      const reads = await loadTrialPieces(continuity, fetcher);
      expect(reads.every((read) => read.availability === 'UNKNOWN_INTERIM' && read.declaration === null)).toBe(true);
    }
  });

  it('copies nothing: reading holds declarations only in memory and never writes or merges ids (ADD-39)', async () => {
    const setItem = jest.spyOn(Storage.prototype, 'setItem');
    const fetcher = jest.fn().mockResolvedValue({ ok: true, json: async () => outputs([puzzle('0004')]) });
    const reads = await loadTrialPieces(parseContinuity(linked), fetcher);
    expect(reads[1].piece.sourceRelationshipId).toBe('r-trial');
    expect(fetcher.mock.calls.every(([, init]) => (init as RequestInit).method === undefined)).toBe(true);
    expect(setItem).not.toHaveBeenCalled();
    setItem.mockRestore();
  });

  it('reads the carried timeline from the trial relationship story and shows nothing as done when it cannot (S04 timeline, ADD-40)', async () => {
    const story = {
      switchOn: true,
      available: true,
      phase: 'END',
      story: {
        componentKind: 'STORY',
        data: { lines: [{ kind: 'DID', text: 'We looked at your local search.', evidenceRef: 'ev1' }] },
      },
    };
    const ok = jest.fn().mockResolvedValue({ ok: true, json: async () => story });
    const read = await loadTrialTimeline(parseContinuity(linked), ok);
    expect(ok.mock.calls[0][0]).toBe('/api/relationships/r-trial/trial-story');
    expect(read?.lines[0].text).toBe('We looked at your local search.');
    const refused = jest.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) });
    expect(await loadTrialTimeline(parseContinuity(linked), refused)).toBeNull();
    expect(await loadTrialTimeline(parseContinuity({ switchOn: true, trialHire: false }), ok)).toBeNull();
  });

  it('one induction whatever the timing, and a confirmed tile is never asked again (D03-02..05, M02-A06-02)', () => {
    expect(['COVER', 'OPEN', 'DONE', undefined].map((phase) => hireTiming(phase as never))).toEqual([
      'BEFORE',
      'DURING',
      'AFTER',
      'UNKNOWN',
    ]);
    expect(mayAskAgain({ done: true })).toBe(false);
    expect(mayAskAgain({ done: false })).toBe(true);
  });

  it('welcomes a confirmed employment once and never a trial (M02-A06-01, J03-05, P02-A06-03)', () => {
    const store = new Map<string, string>();
    const storage = {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
    };
    expect(welcomeDue({ employed: false, seen: false })).toBe(false);
    expect(isEmployed(false, { status: { status: 'ACTIVE' } })).toBe(false);
    expect(isEmployed(false, { status: { status: 'CONVERTED' } })).toBe(true);
    expect(welcomeDue({ employed: true, seen: welcomeSeen('r1', storage) })).toBe(true);
    markWelcomeSeen('r1', storage);
    expect(welcomeDue({ employed: true, seen: welcomeSeen('r1', storage) })).toBe(false);
  });

  it('the welcome thanks, is excited and speaks of our business in a few lines (D06-01..04)', () => {
    const welcome = `${copy.welcomeTitle} ${copy.welcomeLine}`;
    expect(welcome).toMatch(/thank/i);
    expect(welcome).toMatch(/excited/i);
    expect(welcome).toMatch(/our business/i);
    expect(welcome.split(/[.!?]/).filter(Boolean).length).toBeLessThanOrEqual(3);
  });
});
