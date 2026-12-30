// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S07 (D07-02..07, BP05-01..08, R04-01..03, ADD-02, ADD-03, ADD-31); EA-1 §4
// Constitutional basis: C-001, C-059, C-063

import type { OutputPoint } from '@/lib/conversation-events';
import type { InductionCopy } from './copy';
import type { NativeCopy } from '@/lib/native-conversation/copy';
import type { OutputDeclaration, PuzzleData, PuzzleRecent } from '@/lib/puzzle/declaration';
import { readPuzzle } from '@/lib/puzzle/declaration';
import { needsReview, pieceKind, pointState, type PieceKind } from '@/lib/puzzle/state';

// The jigsaw as facts. Labels, groups and order are the declaration's own and are never sorted, renamed or defaulted (ADD-02).
// Nothing here picks a skill: a chosen tile is context only, a versioned subject reference the server resolves.

const statusKeys: Record<PieceKind, keyof NativeCopy> = {
  wt: 'stateWait',
  told: 'stateTold',
  seen: 'stateSeen',
  chk: 'stateCheck',
  ask: 'stateAsking',
  opt: 'stateMissing',
  ok: 'stateConfirmed',
};

export type TileView = {
  pieceId: string;
  label: string;
  categoryId: string;
  category: string;
  needed: boolean;
  kind: PieceKind;
  // The jigsaw's own word for the state, from the reader's language.
  statusKey: keyof NativeCopy;
  value: string;
  sourceLine: string;
  // Seen but not agreed, or contradicted by what was read: stays visible and open for review and correction (ADD-03).
  review: boolean;
  // Only a confirmed tile is done; an interim, waiting or unknown tile is never counted as done.
  done: boolean;
};
export type TileGroup = { categoryId: string; label: string; tiles: TileView[]; done: number; total: number };

export function tileGroups(data: PuzzleData): TileGroup[] {
  return data.categories.map((category) => {
    const tiles = data.pieces
      .filter((piece) => piece.categoryId === category.categoryId)
      .map((piece): TileView => {
        const kind = pieceKind(piece.state, data.phase);
        return {
          pieceId: piece.pieceId,
          label: piece.label,
          categoryId: category.categoryId,
          category: category.label,
          needed: piece.needed,
          kind,
          statusKey: statusKeys[kind],
          value: piece.value,
          sourceLine: piece.sourceLine,
          review: needsReview(kind),
          done: kind === 'ok',
        };
      });
    return {
      categoryId: category.categoryId,
      label: category.label,
      tiles,
      done: tiles.filter((t) => t.done).length,
      total: tiles.length,
    };
  });
}

// ---- Exact selection: a versioned subject reference ----

export type TileSubject = { subjectId: string; subjectVersion: string };
export type TileSelection = {
  componentId: string;
  outputId: string;
  pieceId: string;
  label: string;
  // The jigsaw's state word for the composer chip (ASK, SEEN, CONFIRMED...).
  state: string;
  subject: TileSubject;
};

// The subject is the tile's own id and the version is the declaration that showed it, so a reply to a tile that has since
// changed can be told apart (the server answers stale). A tile the declaration does not hold is never selectable.
export function selectTile(declaration: OutputDeclaration, pieceId: string): TileSelection | null {
  const data = readPuzzle(declaration);
  const piece = data?.pieces.find((item) => item.pieceId === pieceId);
  if (!data || !piece) return null;
  return {
    componentId: declaration.componentId,
    outputId: declaration.outputId,
    pieceId: piece.pieceId,
    label: piece.label,
    state: pointState(piece.state, data.phase),
    subject: { subjectId: piece.pieceId, subjectVersion: declaration.outputId },
  };
}

// A newer declaration of the same component keeps the selection on the same tile at the new version; an older or different
// one changes nothing, and a tile that is gone releases the selection (never a guess at another tile).
export function followSelection(selection: TileSelection, declaration: OutputDeclaration): TileSelection | null {
  if (declaration.componentId !== selection.componentId) return selection;
  if (declaration.outputId < selection.outputId) return selection;
  return selectTile(declaration, selection.pieceId);
}

// What the existing conversation dock reads (it resolves the target by `targetId`), so one choice drives both.
export const pointOf = (selection: TileSelection): OutputPoint => ({
  outputId: selection.outputId,
  targetId: selection.pieceId,
  label: selection.label,
  state: selection.state,
});

// The tile as interaction-envelope context: a subject and an optional registered context key, never a skill.
export const tileEnvelopeContext = (selection: TileSelection, contextKey?: string) => ({
  subject: selection.subject,
  ...(contextKey ? { contextKey } : {}),
});

// ---- Motion states as facts, with a words-only equivalent for reduced motion and assistive technology ----

export type SpokenMode =
  | 'attentive'
  | 'clarifying'
  | 'processing'
  | 'enlightenment'
  | 'gracefulFit'
  | 'celebration'
  | 'celebrationAll';
export type JigsawMode = 'idle' | SpokenMode;

export type LiveFacts = { seq: number; recent: PuzzleRecent; becameDone: boolean };

// What an ACCEPTED contribution made happen, in order. Nothing accepted means no modes: a submission, a clarification, a replay
// and a reload never celebrate.
export function acceptedModes(live: LiveFacts | null): SpokenMode[] {
  if (!live || live.recent.landed.length === 0) return [];
  const modes: SpokenMode[] = ['enlightenment', 'gracefulFit'];
  if (live.becameDone) modes.push('celebrationAll');
  else if (live.recent.completed.length > 0) modes.push('celebration');
  return modes;
}

// A live fact plays once: the caller keeps the last sequence it handled and a repeat (or a re-read of the same turn) gives null.
export function takeLiveOnce(handled: { current: number }, live: LiveFacts | null): LiveFacts | null {
  if (!live || live.seq <= handled.current) return null;
  handled.current = live.seq;
  return live;
}

export function currentMode(input: {
  selected: TileView | null;
  pending: boolean;
  accepted: readonly SpokenMode[];
}): JigsawMode {
  if (input.pending) return 'processing';
  if (input.accepted.length > 0) return input.accepted[input.accepted.length - 1];
  if (!input.selected) return 'idle';
  return input.selected.kind === 'ask' || input.selected.kind === 'chk' ? 'clarifying' : 'attentive';
}

const modeKeys: Record<SpokenMode, keyof InductionCopy> = {
  attentive: 'statusAttentive',
  clarifying: 'statusClarifying',
  processing: 'statusProcessing',
  enlightenment: 'statusEnlightenment',
  gracefulFit: 'statusGracefulFit',
  celebration: 'statusCelebration',
  celebrationAll: 'statusCelebrationAll',
};
export const modeCopyKey = (mode: SpokenMode): keyof InductionCopy => modeKeys[mode];
