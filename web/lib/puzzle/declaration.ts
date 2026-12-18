// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import type { PieceSlot } from './cells';

// The PUZZLE output component (`kindVersion` 1) exactly as the server declares it. Categories, pieces, weights, links and
// labels are data from the agent's domain pack; shared code names none of them (R047).

export const PIECE_STATES = ['WAIT', 'TOLD', 'SEEN', 'CHECK', 'ASKING', 'MISSING', 'CONFIRMED'] as const;
export type PieceState = (typeof PIECE_STATES)[number];
export type PuzzlePhase = 'COVER' | 'OPEN' | 'DONE';

export type PuzzleCategory = {
  categoryId: string;
  label: string;
  labelKey?: string;
  optional: boolean;
  hueIndex: number;
};
export type PuzzlePiece = {
  pieceId: string;
  categoryId: string;
  label: string;
  needed: boolean;
  weight: number;
  state: PieceState;
  value: string;
  basis: string | null;
  sourceLine: string;
  // The source this piece is filled from when connected (R067), as the declaration names it; null for a piece that connects to nothing.
  connectsVia?: string | null;
  layout: PieceSlot['layout'];
};
export type PuzzleLink = { from: string; to: string; reason: string };
export type PuzzleRecent = { landed: string[]; found: string[]; completed: string[] };
export type PuzzleCover = {
  invitation?: string;
  example?: string;
  pointers?: string;
  howItWorks?: string;
  demo?: DemoPiece[];
};
export type DemoPiece = { label: string; value: string; hueIndex: number; col: number; row: number };
export type PuzzleData = {
  phase: PuzzlePhase;
  categories: PuzzleCategory[];
  pieces: PuzzlePiece[];
  links: PuzzleLink[];
  progress: { inPlace: number; total: number; neededDone: number; neededOf: number };
  recent: PuzzleRecent;
  cover: PuzzleCover | null;
  watermark: { working: string; done: string } | null;
};
export type PointTarget = { targetId: string; label: string };

export type OutputDeclaration = {
  schemaVersion?: string;
  outputId: string;
  componentId: string;
  componentKind: string;
  kindVersion: number;
  state?: string;
  title?: { key?: string; text: string };
  data: Record<string, unknown>;
  pointTargets?: PointTarget[];
  fallback?: { type: string; data: { text?: string } }[];
};

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown, fallback = ''): string => (typeof value === 'string' ? value : fallback);
const count = (value: unknown): number => (typeof value === 'number' && Number.isFinite(value) ? value : 0);
const strings = (value: unknown): string[] =>
  Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [];

// Returns null for anything the closed schema would refuse, so the caller draws the plain fallback instead.
export function readPuzzle(declaration: OutputDeclaration): PuzzleData | null {
  if (declaration.componentKind !== 'PUZZLE' || declaration.kindVersion !== 1 || !isRecord(declaration.data))
    return null;
  const data = declaration.data;
  const phase = data.phase;
  if (phase !== 'COVER' && phase !== 'OPEN' && phase !== 'DONE') return null;
  if (!Array.isArray(data.categories) || !Array.isArray(data.pieces)) return null;

  const categories: PuzzleCategory[] = [];
  for (const [index, raw] of data.categories.entries()) {
    if (!isRecord(raw) || typeof raw.categoryId !== 'string') return null;
    const hue = count(raw.hueIndex);
    categories.push({
      categoryId: raw.categoryId,
      label: text(raw.label, raw.categoryId),
      labelKey: typeof raw.labelKey === 'string' ? raw.labelKey : undefined,
      optional: raw.optional === true,
      hueIndex: hue >= 1 && hue <= 7 ? Math.floor(hue) : (index % 7) + 1,
    });
  }
  const known = new Set(categories.map((category) => category.categoryId));
  const pieces: PuzzlePiece[] = [];
  for (const raw of data.pieces) {
    if (!isRecord(raw) || typeof raw.pieceId !== 'string' || typeof raw.categoryId !== 'string') return null;
    if (!known.has(raw.categoryId)) return null;
    if (!PIECE_STATES.includes(raw.state as PieceState)) return null;
    const layout = isRecord(raw.layout)
      ? {
          col: count(raw.layout.col),
          row: count(raw.layout.row),
          w: count(raw.layout.w) || 1,
          h: count(raw.layout.h) || 1,
        }
      : null;
    pieces.push({
      pieceId: raw.pieceId,
      categoryId: raw.categoryId,
      label: text(raw.label, raw.pieceId),
      needed: raw.needed === true,
      weight: count(raw.weight) || 1,
      state: raw.state as PieceState,
      value: text(raw.value),
      basis: typeof raw.basis === 'string' ? raw.basis : null,
      sourceLine: text(raw.sourceLine),
      ...(typeof raw.connectsVia === 'string' && raw.connectsVia.trim()
        ? { connectsVia: raw.connectsVia.trim().toLowerCase() }
        : {}),
      layout,
    });
  }
  const ids = new Set(pieces.map((piece) => piece.pieceId));
  if (ids.size !== pieces.length) return null;
  const links: PuzzleLink[] = Array.isArray(data.links)
    ? data.links.flatMap((raw): PuzzleLink[] =>
        isRecord(raw) &&
        typeof raw.from === 'string' &&
        typeof raw.to === 'string' &&
        ids.has(raw.from) &&
        ids.has(raw.to)
          ? [{ from: raw.from, to: raw.to, reason: text(raw.reason) }]
          : []
      )
    : [];
  const progress = isRecord(data.progress) ? data.progress : {};
  const recent = isRecord(data.recent) ? data.recent : {};
  const cover = isRecord(data.cover) ? data.cover : null;
  const watermark = isRecord(data.watermark) ? data.watermark : null;
  return {
    phase,
    categories,
    pieces,
    links,
    progress: {
      inPlace: count(progress.inPlace),
      total: count(progress.total) || pieces.length,
      neededDone: count(progress.neededDone),
      neededOf: count(progress.neededOf),
    },
    recent: {
      landed: strings(recent.landed).filter((id) => ids.has(id)),
      found: strings(recent.found).filter((id) => ids.has(id)),
      completed: strings(recent.completed).filter((id) => known.has(id)),
    },
    cover: cover
      ? {
          invitation: typeof cover.invitation === 'string' ? cover.invitation : undefined,
          example: typeof cover.example === 'string' ? cover.example : undefined,
          pointers: typeof cover.pointers === 'string' ? cover.pointers : undefined,
          howItWorks: typeof cover.howItWorks === 'string' ? cover.howItWorks : undefined,
          demo: Array.isArray(cover.demo)
            ? cover.demo.flatMap((raw): DemoPiece[] =>
                isRecord(raw) && typeof raw.label === 'string'
                  ? [
                      {
                        label: raw.label,
                        value: text(raw.value),
                        hueIndex: Math.min(7, Math.max(1, Math.floor(count(raw.hueIndex)) || 1)),
                        col: count(raw.col),
                        row: count(raw.row),
                      },
                    ]
                  : []
              )
            : undefined,
        }
      : null,
    watermark: watermark ? { working: text(watermark.working), done: text(watermark.done) } : null,
  };
}
