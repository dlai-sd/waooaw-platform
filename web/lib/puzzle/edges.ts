// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

// The jigsaw edge, ported from the frozen wireframe (`pzEdge`, `pzRev`, `pzD`). An edge is built once, in a fixed
// direction, so the two pieces that share it always agree on the knob.

export type Segment = readonly ['L', number, number] | readonly ['C', number, number, number, number, number, number];
export type Edge = { start: readonly [number, number]; segs: readonly Segment[] };

// A stable value in [0, 1) from a string (FNV-1a), so a knob never changes between two drawings.
export function hashUnit(text: string): number {
  let hash = 2166136261;
  for (let index = 0; index < text.length; index++) {
    hash ^= text.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return (hash >>> 0) / 4294967296;
}

export function pzEdge(x0: number, y0: number, x1: number, y1: number, key: string, flat: boolean): Edge {
  if (flat) return { start: [x0, y0], segs: [['L', x1, y1]] };
  const dx = x1 - x0;
  const dy = y1 - y0;
  const length = Math.hypot(dx, dy);
  const ux = dx / length;
  const uy = dy / length;
  const sign = hashUnit(`${key}s`) < 0.5 ? -1 : 1;
  const offset = 0.36 + hashUnit(`${key}o`) * 0.28;
  const wideness = 0.9 + hashUnit(`${key}w`) * 0.25;
  const height = 0.9 + hashUnit(`${key}h`) * 0.2;
  const at = (t: number, h: number): [number, number] => [
    x0 + ux * length * t - uy * h * sign,
    y0 + uy * length * t + ux * h * sign,
  ];
  const unit = (pixels: number) => pixels / length;
  const a = offset - unit(7);
  const b = offset + unit(7);
  const wl = offset - unit(14 * wideness);
  const wr = offset + unit(14 * wideness);
  const h1 = 7;
  const h2 = 13 * height;
  const h3 = 20 * height;
  return {
    start: [x0, y0],
    segs: [
      ['L', ...at(a, 0)],
      ['C', ...at(a, h1), ...at(wl, h1 + 1), ...at(wl, h2)],
      ['C', ...at(wl, h3), ...at(wr, h3), ...at(wr, h2)],
      ['C', ...at(wr, h1 + 1), ...at(b, h1), ...at(b, 0)],
      ['L', x1, y1],
    ],
  };
}

// The same edge walked the other way, for the piece on the far side.
export function pzRev(edge: Edge): Edge {
  const points: [number, number][] = [[edge.start[0], edge.start[1]]];
  for (const segment of edge.segs) {
    points.push([segment[segment.length - 2] as number, segment[segment.length - 1] as number]);
  }
  const segs: Segment[] = [];
  for (let index = edge.segs.length - 1; index >= 0; index--) {
    const segment = edge.segs[index];
    const point = points[index];
    segs.push(
      segment[0] === 'L'
        ? ['L', point[0], point[1]]
        : ['C', segment[3], segment[4], segment[1], segment[2], point[0], point[1]]
    );
  }
  return { start: points[points.length - 1], segs };
}

export function pzD(edge: Edge): string {
  return edge.segs
    .map((segment) => segment.map((value) => (typeof value === 'number' ? value.toFixed(1) : value)).join(' '))
    .join(' ');
}
