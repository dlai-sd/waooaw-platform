// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { type OutputDeclaration, readPuzzle } from './declaration';
import { needsReview, pieceKind, pointState, readPieceState } from './state';

const declaration = (state: unknown): OutputDeclaration => ({
  outputId: '0001',
  componentId: 'intake',
  componentKind: 'PUZZLE',
  kindVersion: 1,
  data: {
    phase: 'OPEN',
    categories: [{ categoryId: 'c', label: 'Group', optional: false, hueIndex: 1 }],
    pieces: [{ pieceId: 'p', categoryId: 'c', label: 'Piece', needed: true, weight: 1, state, value: '' }],
  },
});

describe('piece states as the adapter names them (WC-221 J-06)', () => {
  it.each([
    ['WAIT', 'WAIT'],
    ['TOLD', 'TOLD'],
    ['SEEN', 'SEEN'],
    ['CHECK', 'CHECK'],
    ['ASKING', 'ASKING'],
    ['MISSING', 'MISSING'],
    ['CONFIRMED', 'CONFIRMED'],
    ['ask', 'ASKING'],
    ['OPTIONAL', 'MISSING'],
    ['REVIEW', 'SEEN'],
    ['STATED', 'TOLD'],
  ])('reads %s as %s', (raw, expected) => {
    expect(readPieceState(raw)).toBe(expected);
  });

  it('reads a state it does not know as plain "not looked at yet", and still draws the board', () => {
    expect(readPieceState('SOMETHING_NEW')).toBe('WAIT');
    expect(readPieceState(undefined)).toBe('WAIT');
    expect(readPieceState('toString')).toBe('WAIT');
    expect(readPuzzle(declaration('SOMETHING_NEW'))?.pieces[0].state).toBe('WAIT');
  });

  it('draws found tiles as a review and confirmed tiles as in place, in every phase', () => {
    expect(pieceKind('SEEN', 'OPEN')).toBe('seen');
    expect(pieceKind('CONFIRMED', 'OPEN')).toBe('ok');
    expect(pieceKind('SEEN', 'DONE')).toBe('ok');
    expect(needsReview('seen')).toBe(true);
    expect(needsReview('chk')).toBe(true);
    expect(needsReview('ok')).toBe(false);
    expect(needsReview('told')).toBe(false);
  });

  it('gives the composer the state word it reads from the pointing', () => {
    expect(pointState('WAIT', 'OPEN')).toBe('WAIT');
    expect(pointState('ASKING', 'OPEN')).toBe('ASK');
    expect(pointState('MISSING', 'OPEN')).toBe('OPTIONAL');
    expect(pointState('SEEN', 'OPEN')).toBe('SEEN');
    expect(pointState('CHECK', 'OPEN')).toBe('CHECK');
    expect(pointState('TOLD', 'OPEN')).toBe('TOLD');
    expect(pointState('CONFIRMED', 'OPEN')).toBe('CONFIRMED');
    expect(pointState('SEEN', 'DONE')).toBe('CONFIRMED');
  });
});
