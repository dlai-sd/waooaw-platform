// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { isMoveKey, nextSpot } from './navigate';

// A 3-column grid of 150 x 122 tiles with one tall tile on the right.
const spots = [
  { pieceId: 'a', x: 0, y: 0, width: 150, height: 122 },
  { pieceId: 'b', x: 150, y: 0, width: 150, height: 122 },
  { pieceId: 'c', x: 300, y: 0, width: 150, height: 244 },
  { pieceId: 'd', x: 0, y: 122, width: 150, height: 122 },
  { pieceId: 'e', x: 150, y: 122, width: 150, height: 122 },
];

describe('arrow keys over the board (WC-221 A-05)', () => {
  it('moves to the next tile in the direction pressed, following the grid', () => {
    expect(nextSpot(spots, 'a', 'ArrowRight')).toBe('b');
    expect(nextSpot(spots, 'b', 'ArrowRight')).toBe('c');
    expect(nextSpot(spots, 'a', 'ArrowDown')).toBe('d');
    expect(nextSpot(spots, 'e', 'ArrowUp')).toBe('b');
    expect(nextSpot(spots, 'e', 'ArrowRight')).toBe('c');
    expect(nextSpot(spots, 'e', 'ArrowLeft')).toBe('d');
  });

  it('stays on the tile at an edge', () => {
    expect(nextSpot(spots, 'a', 'ArrowLeft')).toBe('a');
    expect(nextSpot(spots, 'a', 'ArrowUp')).toBe('a');
    expect(nextSpot(spots, 'c', 'ArrowRight')).toBe('c');
  });

  it('goes to the first and last tile with Home and End, and to the first tile from nowhere', () => {
    expect(nextSpot(spots, 'e', 'Home')).toBe('a');
    expect(nextSpot(spots, 'a', 'End')).toBe('e');
    expect(nextSpot(spots, null, 'ArrowDown')).toBe('a');
    expect(nextSpot([], 'a', 'ArrowDown')).toBeNull();
  });

  it('knows which keys move', () => {
    expect(isMoveKey('ArrowLeft')).toBe(true);
    expect(isMoveKey('Home')).toBe(true);
    expect(isMoveKey('Enter')).toBe(false);
    expect(isMoveKey('Escape')).toBe(false);
  });
});
