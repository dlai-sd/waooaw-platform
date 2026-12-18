// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { packCells } from './cells';
import type { PuzzleCategory, PuzzlePiece } from './declaration';
import { hashUnit, pzD, pzEdge, pzRev } from './edges';
import { buildGeometry, roadPath } from './geometry';
import { roadsFor } from './roads';
import { completeCategories, pieceKind } from './state';

describe('jigsaw edges', () => {
  it('draws a flat border as one straight segment', () => {
    const edge = pzEdge(0, 0, 100, 0, 'k', true);
    expect(edge.segs).toEqual([['L', 100, 0]]);
  });

  it('draws a knob that is stable for a key and different between keys', () => {
    const first = pzD(pzEdge(0, 0, 150, 0, 'h1,2', false));
    expect(pzD(pzEdge(0, 0, 150, 0, 'h1,2', false))).toBe(first);
    expect(pzD(pzEdge(0, 0, 150, 0, 'h3,4', false))).not.toBe(first);
    expect(hashUnit('a')).toBeGreaterThanOrEqual(0);
    expect(hashUnit('a')).toBeLessThan(1);
  });

  it('reverses an edge so that reversing twice returns the same edge', () => {
    const edge = pzEdge(0, 0, 0, 122, 'v1,1', false);
    const back = pzRev(edge);
    expect(back.start).toEqual([0, 122]);
    expect(pzD(pzRev(back))).toBe(pzD(edge));
  });
});

describe('cell packing', () => {
  it('keeps a hinted layout and packs a piece without one into the next free cell', () => {
    const cells = packCells([
      { pieceId: 'a', categoryId: 'x', layout: { col: 0, row: 0, w: 2, h: 1 } },
      { pieceId: 'b', categoryId: 'x' },
    ]);
    expect(cells.find((cell) => cell.pieceId === 'a')).toMatchObject({ col: 0, row: 0, w: 2, h: 1 });
    expect(cells.find((cell) => cell.pieceId === 'b')).toMatchObject({ col: 2, row: 0 });
  });

  it('moves a piece whose slot is taken instead of overlapping it (layout collision)', () => {
    const cells = packCells([
      { pieceId: 'a', categoryId: 'x', layout: { col: 1, row: 0 } },
      { pieceId: 'b', categoryId: 'x', layout: { col: 1, row: 0 } },
    ]);
    const slots = cells.map((cell) => `${cell.col},${cell.row}`);
    expect(new Set(slots).size).toBe(2);
  });
});

describe('puzzle geometry', () => {
  const cells = packCells(
    [
      { pieceId: 'a', categoryId: 'x' },
      { pieceId: 'b', categoryId: 'x' },
      { pieceId: 'c', categoryId: 'y' },
    ],
    2
  );
  const geometry = buildGeometry(cells, 2);

  it('closes every piece path and sizes the view from the cells', () => {
    expect(geometry.shapes).toHaveLength(3);
    for (const shape of geometry.shapes) expect(shape.path).toMatch(/^M.*Z$/);
    expect(geometry.rows).toBe(2);
    expect(geometry.viewWidth).toBeGreaterThan(geometry.viewHeight / 2);
  });

  it('gives two neighbouring pieces the same seam, so their knob fits', () => {
    const between = geometry.seams.filter((seam) => seam.a === 'a' && seam.b === 'b');
    expect(between).toHaveLength(1);
    const shapeA = geometry.shapes.find((shape) => shape.pieceId === 'a');
    const shapeB = geometry.shapes.find((shape) => shape.pieceId === 'b');
    const knob = (path: string | undefined) => (path?.match(/C [-\d. ]+/g) ?? []).length;
    expect(knob(shapeA?.path)).toBeGreaterThan(0);
    expect(knob(shapeB?.path)).toBeGreaterThan(0);
  });

  it('bends a road between two piece centres', () => {
    expect(roadPath([0, 0], [100, 0])).toMatch(/^M0 0 Q.* 100 0$/);
  });
});

describe('piece states and roads', () => {
  const categories: PuzzleCategory[] = [
    { categoryId: 'x', label: 'X', optional: false, hueIndex: 1 },
    { categoryId: 'y', label: 'Y', optional: false, hueIndex: 2 },
  ];
  const piece = (pieceId: string, categoryId: string, state: PuzzlePiece['state']): PuzzlePiece => ({
    pieceId,
    categoryId,
    label: pieceId,
    needed: true,
    weight: 1,
    state,
    value: '',
    basis: null,
    sourceLine: '',
    layout: null,
  });

  it('maps the seven server states to the seven drawn kinds', () => {
    expect((['WAIT', 'TOLD', 'SEEN', 'CHECK', 'ASKING', 'MISSING', 'CONFIRMED'] as const).map((s) => pieceKind(s, 'OPEN'))).toEqual([
      'wt',
      'told',
      'seen',
      'chk',
      'ask',
      'opt',
      'ok',
    ]);
    expect(pieceKind('SEEN', 'DONE')).toBe('ok');
  });

  it('completes a category only when every needed piece in it is in place; optional pieces never hold it back', () => {
    const pieces = [piece('a', 'x', 'CONFIRMED'), piece('b', 'x', 'MISSING'), piece('c', 'y', 'SEEN')];
    expect([...completeCategories(categories, pieces, 'OPEN')]).toEqual(['x']);
  });

  it('runs a dotted road from a landed piece to a found one, using only declared links', () => {
    const links = [{ from: 'a', to: 'b', reason: 'because' }];
    expect(roadsFor(['b'], ['a'], links)).toEqual([{ from: 'a', to: 'b', reason: 'because' }]);
    expect(roadsFor(['c'], ['a'], links)).toEqual([]);
  });
});
