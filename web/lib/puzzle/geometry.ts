// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import type { Cell } from './cells';
import { type Edge, pzD, pzEdge, pzRev } from './edges';

export type Metrics = { W: number; H: number; PAD: number; keyPrefix?: string };
export const DEFAULT_METRICS: Metrics = { W: 150, H: 122, PAD: 30 };

export type PieceShape = {
  pieceId: string;
  path: string;
  x: number;
  y: number;
  width: number;
  height: number;
  area: number;
  centre: readonly [number, number];
};
export type Seam = { d: string; a: string | null; b: string | null };
export type Geometry = {
  columns: number;
  rows: number;
  viewWidth: number;
  viewHeight: number;
  shapes: PieceShape[];
  seams: Seam[];
};

// A knob appears only where two different pieces meet, and both pieces read the same edge, so they always fit.
export function buildGeometry(cells: readonly Cell[], columns: number, metrics: Metrics = DEFAULT_METRICS): Geometry {
  const { W, H, PAD } = metrics;
  const prefix = metrics.keyPrefix ?? '';
  const at = new Map<string, string>();
  for (const cell of cells) {
    for (let i = 0; i < cell.w; i++)
      for (let j = 0; j < cell.h; j++) at.set(`${cell.col + i},${cell.row + j}`, cell.pieceId);
  }
  const rows = cells.length ? Math.max(...cells.map((cell) => cell.row + cell.h)) : 0;
  const cols = Math.max(columns, cells.length ? Math.max(...cells.map((cell) => cell.col + cell.w)) : 0);
  const X = (col: number) => PAD + col * W;
  const Y = (row: number) => PAD + row * H;
  const owner = (col: number, row: number) => at.get(`${col},${row}`) ?? null;
  const horizontal = (col: number, row: number, a: string | null, b: string | null): Edge =>
    pzEdge(X(col), Y(row), X(col + 1), Y(row), `${prefix}h${col},${row}`, !(a && b && a !== b));
  const vertical = (col: number, row: number, a: string | null, b: string | null): Edge =>
    pzEdge(X(col), Y(row), X(col), Y(row + 1), `${prefix}v${col},${row}`, !(a && b && a !== b));

  const shapes: PieceShape[] = cells.map((cell) => {
    const id = cell.pieceId;
    const parts: Edge[] = [];
    for (let i = 0; i < cell.w; i++)
      parts.push(horizontal(cell.col + i, cell.row, owner(cell.col + i, cell.row - 1), id));
    for (let j = 0; j < cell.h; j++)
      parts.push(vertical(cell.col + cell.w, cell.row + j, id, owner(cell.col + cell.w, cell.row + j)));
    for (let i = cell.w - 1; i >= 0; i--) {
      parts.push(pzRev(horizontal(cell.col + i, cell.row + cell.h, id, owner(cell.col + i, cell.row + cell.h))));
    }
    for (let j = cell.h - 1; j >= 0; j--) {
      parts.push(pzRev(vertical(cell.col, cell.row + j, owner(cell.col - 1, cell.row + j), id)));
    }
    return {
      pieceId: id,
      path: `M${X(cell.col)} ${Y(cell.row)} ${parts.map(pzD).join(' ')} Z`,
      x: X(cell.col),
      y: Y(cell.row),
      width: cell.w * W,
      height: cell.h * H,
      area: cell.w * cell.h,
      centre: [X(cell.col) + (cell.w * W) / 2, Y(cell.row) + (cell.h * H) / 2],
    };
  });

  const seams: Seam[] = [];
  const line = (edge: Edge, a: string | null, b: string | null) =>
    seams.push({ d: `M${edge.start[0].toFixed(1)} ${edge.start[1].toFixed(1)} ${pzD(edge)}`, a, b });
  for (let row = 0; row <= rows; row++) {
    for (let col = 0; col < cols; col++) {
      const a = owner(col, row - 1);
      const b = owner(col, row);
      if ((a || b) && a !== b) line(horizontal(col, row, a, b), a, b);
    }
  }
  for (let col = 0; col <= cols; col++) {
    for (let row = 0; row < rows; row++) {
      const a = owner(col - 1, row);
      const b = owner(col, row);
      if ((a || b) && a !== b) line(vertical(col, row, a, b), a, b);
    }
  }
  return {
    columns: cols,
    rows,
    viewWidth: PAD * 2 + cols * W,
    viewHeight: PAD * 2 + rows * H,
    shapes,
    seams,
  };
}

// A dotted road from one piece to another, bent a little so two roads never lie on each other.
export function roadPath(from: readonly [number, number], to: readonly [number, number]): string {
  const [x0, y0] = from;
  const [x1, y1] = to;
  const mx = (x0 + x1) / 2;
  const my = (y0 + y1) / 2;
  const dx = x1 - x0;
  const dy = y1 - y0;
  const bend = 0.18;
  return `M${x0} ${y0} Q${mx - dy * bend} ${my + dx * bend} ${x1} ${y1}`;
}
