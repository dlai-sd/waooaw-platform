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

// Names the server or an older agent may use for a state; anything else is read as plain "not looked at yet", never refused.
const aliases: Record<string, PieceState> = {
  ASK: 'ASKING',
  OPTIONAL: 'MISSING',
  REVIEW: 'SEEN',
  FOUND: 'SEEN',
  INFERRED: 'SEEN',
  STATED: 'TOLD',
};

export function readPieceState(raw: unknown): PieceState {
  const name = typeof raw === 'string' ? raw.trim().toUpperCase() : '';
  if (Object.prototype.hasOwnProperty.call(kinds, name)) return name as PieceState;
  return Object.prototype.hasOwnProperty.call(aliases, name) ? aliases[name] : 'WAIT';
}

// The state word the conversation dock reads from the pointing target: the piece model's names, with ASK and OPTIONAL as the dock
// says them.
export function pointState(state: PieceState, phase: PuzzlePhase): string {
  const kind = pieceKind(state, phase);
  if (kind === 'ok') return 'CONFIRMED';
  return state === 'ASKING' ? 'ASK' : state === 'MISSING' ? 'OPTIONAL' : state;
}

// A tile the customer is asked to look at: found by the agent (seen) or contradicted by what it read (check).
export const needsReview = (kind: PieceKind): boolean => kind === 'seen' || kind === 'chk';

// Once induction is approved, what was told or seen counts as in place.
export function pieceKind(state: PieceState, phase: PuzzlePhase): PieceKind {
  const kind = kinds[state] ?? 'wt';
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
