'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S07 (D07-02..07, BP05-03..08, R04-01..03, J02-01..05, AR-04, AR-05, D08-01); EA-1 §4
// Constitutional basis: C-001, C-059, C-063

import { useCallback, useEffect, useRef, useState } from 'react';
import { PuzzleBoard, type LiveUpdate } from '@/components/native-conversation/PuzzleBoard';
import { setPointTarget, subscribePointTarget } from '@/lib/conversation-events';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import { readPuzzle, type OutputDeclaration, type PuzzlePiece } from '@/lib/puzzle/declaration';
import type { InductionCopy } from '@/lib/experience/induction/copy';
import {
  acceptedModes,
  currentMode,
  followSelection,
  modeCopyKey,
  pointOf,
  selectTile,
  takeLiveOnce,
  tileGroups,
  type SpokenMode,
  type TileSelection,
} from '@/lib/experience/induction/tiles';
import { TileList } from './TileList';
import './induction.css';

const ACCEPTED_LINES_MS = 8000;

// The authoritative jigsaw with a tile list and a status line beside it. The board is the existing PuzzleBoard, untouched: its
// attentive eye, brain, graceful fit and one-shot celebration follow the server's facts only, and its own reduced-motion rule
// applies. This stage adds what motion alone cannot give: exact tile selection as a versioned subject (context only, never a
// skill), the equivalent list, and a words-only status that says the same thing as the animation. D08 geometry is unchanged.
export function InductionStage({
  declaration,
  copy,
  xcopy,
  thinking,
  live,
  approvalReady = false,
  connectedIds,
  onSelect,
}: {
  declaration: OutputDeclaration;
  copy: NativeCopy;
  xcopy: InductionCopy;
  // A contribution is pending: the professional is reading it.
  thinking: boolean;
  live: LiveUpdate | null;
  approvalReady?: boolean;
  connectedIds?: ReadonlySet<string>;
  // The exact chosen tile as a versioned subject reference, or null when released.
  onSelect?: (selection: TileSelection | null) => void;
}) {
  const data = readPuzzle(declaration);
  const [selection, setSelection] = useState<TileSelection | null>(null);
  const [accepted, setAccepted] = useState<SpokenMode[]>([]);
  const handled = useRef(live?.seq ?? 0);
  const chosen = useRef<TileSelection | null>(null);
  chosen.current = selection;

  const choose = useCallback(
    (next: TileSelection | null) => {
      chosen.current = next;
      setSelection(next);
      setAccepted([]);
      setPointTarget(next ? pointOf(next) : null, next ? undefined : 'cleared');
      onSelect?.(next);
    },
    [onSelect]
  );

  // The conversation or another panel releases or moves the pointing: the board follows it.
  useEffect(
    () =>
      subscribePointTarget((change) => {
        if (!change.target) {
          if (chosen.current) {
            chosen.current = null;
            setSelection(null);
            onSelect?.(null);
          }
          return;
        }
        if (change.target.targetId === chosen.current?.pieceId) return;
        const next = selectTile(declaration, change.target.targetId);
        if (next) {
          chosen.current = next;
          setSelection(next);
          onSelect?.(next);
        }
      }),
    [declaration, onSelect]
  );

  // A newer declaration keeps the choice on the same tile at the new version; a tile that is gone releases it.
  useEffect(() => {
    const current = chosen.current;
    if (!current) return;
    const next = followSelection(current, declaration);
    if (next === current) return;
    if (!next) return choose(null);
    chosen.current = next;
    setSelection(next);
    setPointTarget(pointOf(next));
    onSelect?.(next);
  }, [declaration, choose, onSelect]);

  // An accepted contribution speaks once; a reload or a repeat of the same turn is not a new fact.
  // biome-ignore lint/correctness/useExhaustiveDependencies: keyed on the turn sequence alone
  useEffect(() => {
    const fact = takeLiveOnce(handled, live);
    if (!fact) return undefined;
    const modes = acceptedModes(fact);
    setAccepted(modes);
    if (!modes.length) return undefined;
    const timer = window.setTimeout(() => setAccepted([]), ACCEPTED_LINES_MS);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [live?.seq]);

  if (!data) return <p className="xi-empty">{xcopy.tilesNone}</p>;

  const tile = selection
    ? (tileGroups(data)
        .flatMap((group) => group.tiles)
        .find((item) => item.pieceId === selection.pieceId) ?? null)
    : null;
  const mode = currentMode({ selected: tile, pending: thinking, accepted });
  const lines =
    mode === 'idle'
      ? []
      : (accepted.length && !thinking ? accepted : [mode]).map((item) =>
          fillCopy(xcopy[modeCopyKey(item)], { piece: tile?.label ?? selection?.label ?? '' })
        );

  return (
    <div className="xi-stage" data-mode={mode}>
      <PuzzleBoard
        approvalReady={approvalReady}
        connectedIds={connectedIds}
        copy={copy}
        data={data}
        live={live}
        onClear={() => choose(null)}
        onPoint={(piece: PuzzlePiece) =>
          choose(selection?.pieceId === piece.pieceId ? null : selectTile(declaration, piece.pieceId))
        }
        selectedId={selection?.pieceId ?? null}
        thinking={thinking}
      />
      <output aria-label={xcopy.statusRegion} aria-live="polite" className="xi-status">
        {lines.join(' ')}
      </output>
      <TileList
        copy={copy}
        data={data}
        onSelect={(pieceId) => choose(selection?.pieceId === pieceId ? null : selectTile(declaration, pieceId))}
        selectedId={selection?.pieceId ?? null}
        xcopy={xcopy}
      />
    </div>
  );
}
