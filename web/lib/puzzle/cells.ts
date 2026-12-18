// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

// Packing of pieces into grid cells. `layout` is a hint from the agent pack; a piece without one, or whose slot is taken
// (a layout collision), is packed into the next free cell. Nothing here names an agent or a category (R047).

export const DEFAULT_COLUMNS = 6;

export type PieceSlot = {
  pieceId: string;
  categoryId: string;
  layout?: { col: number; row: number; w?: number; h?: number } | null;
};

export type Cell = {
  pieceId: string;
  categoryId: string;
  col: number;
  row: number;
  w: number;
  h: number;
};

const key = (col: number, row: number) => `${col},${row}`;
const whole = (value: unknown, fallback: number) =>
  typeof value === 'number' && Number.isInteger(value) && value >= 0 ? value : fallback;

export function packCells(pieces: readonly PieceSlot[], columns = DEFAULT_COLUMNS): Cell[] {
  const occupied = new Set<string>();
  const placed: Cell[] = [];
  const loose: PieceSlot[] = [];
  const width = Math.max(
    columns,
    ...pieces.map((piece) => (piece.layout ? whole(piece.layout.col, 0) + Math.max(1, whole(piece.layout.w, 1)) : 0))
  );
  const free = (col: number, row: number, w: number, h: number) => {
    if (col + w > width) return false;
    for (let i = 0; i < w; i++) for (let j = 0; j < h; j++) if (occupied.has(key(col + i, row + j))) return false;
    return true;
  };
  const take = (cell: Cell) => {
    for (let i = 0; i < cell.w; i++) for (let j = 0; j < cell.h; j++) occupied.add(key(cell.col + i, cell.row + j));
    placed.push(cell);
  };
  for (const piece of pieces) {
    const layout = piece.layout;
    if (!layout) {
      loose.push(piece);
      continue;
    }
    const w = Math.max(1, whole(layout.w, 1));
    const h = Math.max(1, whole(layout.h, 1));
    const col = whole(layout.col, 0);
    const row = whole(layout.row, 0);
    if (free(col, row, w, h)) take({ pieceId: piece.pieceId, categoryId: piece.categoryId, col, row, w, h });
    else loose.push(piece);
  }
  let row = 0;
  let col = 0;
  for (const piece of loose) {
    while (!free(col, row, 1, 1)) {
      col++;
      if (col >= width) {
        col = 0;
        row++;
      }
    }
    take({ pieceId: piece.pieceId, categoryId: piece.categoryId, col, row, w: 1, h: 1 });
  }
  return placed;
}
