// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S07 (BP05-01, BP05-02, J02-01, ADD-02, ADD-03, ADD-31)
// Constitutional basis: C-059, C-063

import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import type { InductionCopy } from '@/lib/experience/induction/copy';
import { tileGroups, type TileView } from '@/lib/experience/induction/tiles';
import type { PuzzleData } from '@/lib/puzzle/declaration';

// A non-colour cue for each state: a glyph and the jigsaw's own word, so the list says what the board shows (ADD-32).
const glyph = { wt: '○', told: '…', seen: '!', chk: '!', ask: '?', opt: '–', ok: '✓' } as const;

function Tile({
  tile,
  copy,
  xcopy,
  selected,
  onSelect,
}: { tile: TileView; copy: NativeCopy; xcopy: InductionCopy; selected: boolean; onSelect: (pieceId: string) => void }) {
  const detail = `xi-tile-${tile.pieceId}`;
  const purpose = fillCopy(tile.needed ? xcopy.tilesPurposeNeeded : xcopy.tilesPurposeOptional, {
    category: tile.category,
  });
  return (
    <li className="xi-tile" data-review={tile.review ? 'true' : undefined} data-state={tile.kind}>
      <button
        aria-describedby={detail}
        aria-label={`${tile.label}. ${copy[tile.statusKey]}${selected ? `. ${xcopy.tilesSelected}` : ''}`}
        aria-pressed={selected}
        onClick={() => onSelect(tile.pieceId)}
        type="button"
      >
        {tile.label}
      </button>
      <span className="xi-state">
        <span aria-hidden="true">{glyph[tile.kind]}</span> {copy[tile.statusKey]}
      </span>
      <span className="xi-detail" id={detail}>
        <span>
          {tile.needed ? xcopy.tilesNeeded : xcopy.tilesOptional}. {xcopy.tilesPurpose}: {purpose}
        </span>
        {tile.value ? (
          <span>
            {' '}
            {xcopy.tilesValue}: {tile.value}.
          </span>
        ) : null}
        {tile.sourceLine ? (
          <span>
            {' '}
            {xcopy.tilesSource}: {tile.sourceLine}.
          </span>
        ) : null}
        {tile.review ? <strong> {xcopy.tilesReview}.</strong> : null}
      </span>
    </li>
  );
}

// The equivalent list of the jigsaw for assistive technology and for anyone who prefers words: the declaration's own groups and
// order, each tile with its purpose and status, and a button that chooses exactly that tile. Nothing is sorted or renamed here.
export function TileList({
  data,
  copy,
  xcopy,
  selectedId,
  onSelect,
}: {
  data: PuzzleData;
  copy: NativeCopy;
  xcopy: InductionCopy;
  selectedId: string | null;
  onSelect: (pieceId: string) => void;
}) {
  const groups = tileGroups(data);
  if (groups.every((group) => group.tiles.length === 0)) return <p className="xi-empty">{xcopy.tilesNone}</p>;
  return (
    <section aria-label={xcopy.tilesLabel} className="xi-tiles">
      <p>{fillCopy(xcopy.tilesProgress, { done: data.progress.inPlace, total: data.progress.total })}</p>
      {groups.map((group) =>
        group.tiles.length ? (
          <section aria-label={group.label} className="xi-group" key={group.categoryId}>
            <h4>{fillCopy(xcopy.tilesCategory, { label: group.label, done: group.done, total: group.total })}</h4>
            <ul>
              {group.tiles.map((tile) => (
                <Tile
                  copy={copy}
                  key={tile.pieceId}
                  onSelect={onSelect}
                  selected={selectedId === tile.pieceId}
                  tile={tile}
                  xcopy={xcopy}
                />
              ))}
            </ul>
          </section>
        ) : null
      )}
    </section>
  );
}
