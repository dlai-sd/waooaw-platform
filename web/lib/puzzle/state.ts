// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import type { PieceState, PuzzleCategory, PuzzlePiece, PuzzlePhase } from './declaration';

// The seven states, as the classes the stylesheet draws.
export type PieceKind = 'wt' | 'told' | 'seen' | 'chk' | 'ask' | 'opt' | 'ok';

const kinds: Record<PieceState, PieceKind> = {
  WAIT: 'wt',
  TOLD: 'told',
  SEEN: 'seen',
  CHECK: 'chk',
  ASKING: 'ask',
  MISSING: 'opt',
  CONFIRMED: 'ok',
};

// Once induction is approved, what was told or seen counts as in place.
export function pieceKind(state: PieceState, phase: PuzzlePhase): PieceKind {
  const kind = kinds[state];
  return phase === 'DONE' && (kind === 'seen' || kind === 'told') ? 'ok' : kind;
}

// A category is complete when every piece it needs is in place; optional pieces never hold it back.
export function completeCategories(
  categories: readonly PuzzleCategory[],
  pieces: readonly PuzzlePiece[],
  phase: PuzzlePhase
): Set<string> {
  const complete = new Set<string>();
  for (const category of categories) {
    const needed = pieces.filter(
      (piece) => piece.categoryId === category.categoryId && pieceKind(piece.state, phase) !== 'opt'
    );
    if (needed.length && needed.every((piece) => pieceKind(piece.state, phase) === 'ok'))
      complete.add(category.categoryId);
  }
  return complete;
}
