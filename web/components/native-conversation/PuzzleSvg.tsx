'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { type CSSProperties, type KeyboardEvent, type ReactElement, useEffect, useMemo, useRef, useState } from 'react';
import { Eye } from 'lucide-react';
import type { NativeCopy } from '@/lib/native-conversation/copy';
import { DEFAULT_COLUMNS, packCells } from '@/lib/puzzle/cells';
import type { PuzzleCategory, PuzzleData, PuzzlePiece } from '@/lib/puzzle/declaration';
import { buildGeometry, roadPath } from '@/lib/puzzle/geometry';
import { isMoveKey, nextSpot } from '@/lib/puzzle/navigate';
import type { Road } from '@/lib/puzzle/roads';
import { type PieceKind, needsReview, pieceKind } from '@/lib/puzzle/state';
import { hashUnit } from '@/lib/puzzle/edges';
import { Watermark } from './PieceMark';

export type Fresh = { given: boolean; snap: boolean; landed: boolean; delay: number };

type Props = {
  data: PuzzleData;
  pieces: readonly PuzzlePiece[];
  copy: NativeCopy;
  selectedId: string | null;
  foundIds: ReadonlySet<string>;
  roads: readonly Road[];
  fresh: ReadonlyMap<string, Fresh>;
  burstCategories: ReadonlySet<string>;
  burstAll: boolean;
  interactive: boolean;
  // Pieces whose source is connected, read-only (R067): lit, and with a plain status line.
  connectedIds?: ReadonlySet<string>;
  onPoint?: (piece: PuzzlePiece) => void;
  // Escape lets the pointed tile go.
  onClear?: () => void;
  // A phone shows one group of pieces in two columns at a time.
  compact?: boolean;
};

const BLUR = [
  { id: 'ntp-b0', dx: 1, dy: 2, sd: 2, op: 0.4, surface: 3 },
  { id: 'ntp-b1', dx: 3, dy: 6, sd: 4, op: 0.5, surface: 4 },
  { id: 'ntp-b2', dx: 7, dy: 14, sd: 8, op: 0.55, surface: 6 },
];

// Bevel and shadow, one filter for each height a piece can have: flat, set, raised.
function Filters() {
  return (
    <defs>
      <linearGradient id="ntp-sheen" x1="0" x2="0.7" y1="0" y2="1">
        <stop className="nt-sheen-hi" offset="0" />
        <stop className="nt-sheen-mid" offset="0.45" />
        <stop className="nt-sheen-lo" offset="1" />
      </linearGradient>
      {BLUR.map((level) => (
        <filter
          colorInterpolationFilters="sRGB"
          height="150%"
          id={level.id}
          key={level.id}
          width="140%"
          x="-20%"
          y="-20%"
        >
          <feComponentTransfer in="SourceAlpha" result="s">
            <feFuncA slope="40" type="linear" />
          </feComponentTransfer>
          <feGaussianBlur in="s" result="b" stdDeviation="2.2" />
          <feSpecularLighting
            className="nt-lit"
            in="b"
            result="sp"
            specularConstant=".9"
            specularExponent="16"
            surfaceScale={level.surface}
          >
            <feDistantLight azimuth="235" elevation="45" />
          </feSpecularLighting>
          <feComposite in="sp" in2="s" operator="in" result="hi" />
          <feGaussianBlur in="s" result="sb" stdDeviation={level.sd} />
          <feOffset dx={level.dx} dy={level.dy} in="sb" result="so" />
          <feFlood className="nt-shade" floodOpacity={level.op} />
          <feComposite in2="so" operator="in" result="sh" />
          <feComposite in="sh" in2="s" operator="out" result="shout" />
          <feMerge>
            <feMergeNode in="shout" />
            <feMergeNode in="SourceGraphic" />
            <feMergeNode in="hi" />
          </feMerge>
        </filter>
      ))}
    </defs>
  );
}

function Burst({
  at,
  delay,
  count,
  hue,
}: { at: readonly [number, number]; delay: number; count: number; hue: string }) {
  const style = { '--dl': `${delay.toFixed(2)}s`, '--h': hue } as CSSProperties;
  return (
    <g className="nt-burst" style={style} transform={`translate(${at[0].toFixed(0)} ${at[1].toFixed(0)})`}>
      <circle className="nt-ring" r="8" />
      {Array.from({ length: count }, (_, k) => {
        const angle = (k / count) * 6.283 + hashUnit(`${at[0]}${k}`);
        const distance = 50 + hashUnit(`${at[1]}d${k}`) * 50;
        const spark = {
          '--dx': `${(Math.cos(angle) * distance).toFixed(0)}px`,
          '--dy': `${(Math.sin(angle) * distance).toFixed(0)}px`,
        } as CSSProperties;
        return (
          <circle className={`nt-spark s${k % 3}`} key={`${at[0]}-${at[1]}-${k}`} r={2.5 + (k % 3)} style={spark} />
        );
      })}
    </g>
  );
}

function stateText(kind: PieceKind, copy: NativeCopy): string {
  switch (kind) {
    case 'ok':
      return copy.stateConfirmed;
    case 'seen':
      return copy.stateSeen;
    case 'told':
      return copy.stateTold;
    case 'chk':
      return copy.stateCheck;
    case 'ask':
      return copy.stateAsking;
    case 'opt':
      return copy.stateMissing;
    default:
      return '';
  }
}

// A phone shows the same pieces in fewer columns instead of the whole wide board shrunk to unreadable text (R061).
function columnsFor(width: number): number {
  if (width <= 0 || width >= 700) return DEFAULT_COLUMNS;
  return width >= 520 ? 4 : 2;
}

function focusTile(svg: SVGSVGElement | null, id: string): void {
  const tile = Array.from(svg?.querySelectorAll('[data-piece]') ?? []).find(
    (element) => element.getAttribute('data-piece') === id
  );
  (tile as unknown as { focus?: () => void } | undefined)?.focus?.();
}

export function PuzzleSvg({
  data,
  pieces,
  copy,
  selectedId,
  foundIds,
  roads,
  fresh,
  burstCategories,
  burstAll,
  interactive,
  connectedIds,
  onPoint,
  onClear,
  compact = false,
}: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [measured, setMeasured] = useState(DEFAULT_COLUMNS);
  const columns = compact ? 2 : measured;
  // One Tab stop for the whole board: the tile last focused (else the pointed one, else the first) holds it, and the arrows move it.
  const [roving, setRoving] = useState<string | null>(null);
  const keyboardFocus = useRef<string | null>(null);
  useEffect(() => {
    const element = svgRef.current;
    if (!interactive || !element || typeof ResizeObserver === 'undefined') return undefined;
    const watch = new ResizeObserver(() => setMeasured(columnsFor(element.clientWidth)));
    watch.observe(element);
    return () => watch.disconnect();
  }, [interactive]);
  const reflowed = columns !== DEFAULT_COLUMNS;
  const geometry = useMemo(
    () =>
      buildGeometry(
        packCells(
          pieces.map((piece) => ({
            pieceId: piece.pieceId,
            categoryId: piece.categoryId,
            layout: reflowed ? null : piece.layout,
          })),
          columns
        ),
        columns
      ),
    [pieces, columns, reflowed]
  );
  const byId = useMemo(() => new Map(pieces.map((piece) => [piece.pieceId, piece])), [pieces]);
  const categories = new Map<string, PuzzleCategory>(
    data.categories.map((category) => [category.categoryId, category])
  );
  const shapeOf = new Map(geometry.shapes.map((shape) => [shape.pieceId, shape]));
  const spots = geometry.shapes.map((shape) => ({
    pieceId: shape.pieceId,
    x: shape.x,
    y: shape.y,
    width: shape.width,
    height: shape.height,
  }));
  const tabStop = [roving, selectedId].find((id) => id && shapeOf.has(id)) ?? geometry.shapes[0]?.pieceId ?? null;
  // Pointing lifts the tile to the top of the drawing, which moves its node; a keyboard user keeps the focus on it.
  // biome-ignore lint/correctness/useExhaustiveDependencies: the focus is restored once for each change of the pointed tile
  useEffect(() => {
    const id = keyboardFocus.current;
    keyboardFocus.current = null;
    if (id) focusTile(svgRef.current, id);
  }, [selectedId]);
  const kindOf = (piece: PuzzlePiece) => pieceKind(piece.state, data.phase);
  const done = data.phase === 'DONE';
  // The "understood" line is the approval's reward. While the board is being worked it stays clean: a faint line of text
  // showing through the gaps between the pieces read as a rendering fault.
  const [markA, markB] = [data.watermark?.done || copy.watermarkDone1, copy.watermarkDone2];

  const base: ReactElement[] = [];
  const raised: ReactElement[] = [];
  const sparks: ReactElement[] = [];
  for (const shape of geometry.shapes) {
    const piece = byId.get(shape.pieceId);
    if (!piece) continue;
    const category = categories.get(piece.categoryId);
    const hue = `var(--color-puzzle-${category?.hueIndex ?? 1})`;
    const kind = kindOf(piece);
    const effect = fresh.get(piece.pieceId);
    const selected = selectedId === piece.pieceId;
    const connected = connectedIds?.has(piece.pieceId) === true;
    const loose = kind === 'seen' || kind === 'told' || kind === 'chk';
    const angle = loose ? ((hashUnit(piece.pieceId) - 0.5) * 3).toFixed(2) : '0';
    const scale = loose ? 0.95 : kind === 'ask' ? 0.97 : 1;
    const fromRight = kind === 'told';
    const fx = fromRight ? 520 + hashUnit(`${piece.pieceId}x`) * 140 : (hashUnit(`${piece.pieceId}x`) - 0.5) * 320;
    const fy = fromRight ? 60 + (hashUnit(`${piece.pieceId}y`) - 0.5) * 260 : -(geometry.viewHeight * 0.7);
    const status = selected ? copy.listening : foundIds.has(piece.pieceId) ? copy.foundThis : stateText(kind, copy);
    const empty =
      kind === 'opt' ? copy.emptyMissing : kind === 'ask' ? copy.emptyAsking : kind === 'wt' ? '' : copy.emptyWait;
    const reviewing = needsReview(kind);
    const classes = [
      'nt-pc',
      kind,
      foundIds.has(piece.pieceId) ? 'found' : '',
      selected ? 'sel' : '',
      connected ? 'conn' : '',
      effect?.given ? 'fly' : effect?.snap ? 'snap' : '',
    ]
      .filter(Boolean)
      .join(' ');
    const label = `${piece.label}: ${stateText(kind, copy) || copy.stateWait}${piece.value ? `. ${piece.value}` : ''}${reviewing ? `. ${copy.reviewMe}` : ''}${connected ? `. ${copy.pieceConnected}` : ''}`;
    const style = {
      '--h': hue,
      '--dl': `${(effect?.delay ?? 0).toFixed(2)}s`,
      '--fx': `${fx.toFixed(0)}px`,
      '--fy': `${fy.toFixed(0)}px`,
      '--fr': `${((hashUnit(`${piece.pieceId}r`) - 0.5) * 40).toFixed(0)}deg`,
    } as CSSProperties;
    const handlers = interactive
      ? {
          tabIndex: piece.pieceId === tabStop ? 0 : -1,
          role: 'button' as const,
          'aria-pressed': selected,
          onClick: () => onPoint?.(piece),
          onFocus: () => setRoving(piece.pieceId),
          onKeyDown: (event: KeyboardEvent<SVGGElement>) => {
            if (event.key === 'Enter' || event.key === ' ') {
              event.preventDefault();
              keyboardFocus.current = piece.pieceId;
              onPoint?.(piece);
            } else if (event.key === 'Escape') {
              onClear?.();
            } else if (isMoveKey(event.key)) {
              event.preventDefault();
              const next = nextSpot(spots, piece.pieceId, event.key);
              if (next) {
                setRoving(next);
                focusTile(svgRef.current, next);
              }
            }
          },
        }
      : { 'aria-hidden': true as const };
    const group = (
      <g
        aria-label={interactive ? label : undefined}
        className={classes}
        data-piece={piece.pieceId}
        data-state={piece.state}
        key={piece.pieceId}
        style={style}
        {...handlers}
      >
        <title>{piece.value || piece.label}</title>
        <path
          className="nt-pcp"
          d={shape.path}
          style={{ transform: `rotate(${angle}deg) scale(${scale})` } as CSSProperties}
        />
        <path
          className="nt-pcs"
          d={shape.path}
          style={{ transform: `rotate(${angle}deg) scale(${scale})` } as CSSProperties}
        />
        <foreignObject height={shape.height - 44} width={shape.width - 32} x={shape.x + 16} y={shape.y + 24}>
          <div className={`nt-pf a${shape.area}${reviewing ? ' rev' : ''}`}>
            <Watermark piece={piece} />
            {reviewing ? (
              <>
                <i className="nt-rev">
                  <Eye size={13} strokeWidth={2.4} />
                </i>
                <span className="visually-hidden">{copy.reviewMe}</span>
              </>
            ) : null}
            <span className="nt-pfl">
              {piece.label}
              {piece.needed ? (
                <i className="nt-star" title={copy.needed}>
                  ★
                </i>
              ) : null}
            </span>
            <span className="nt-pfv">{piece.value || <em>{empty}</em>}</span>
            <span className={`nt-pfs ${kind}`}>
              <i />
              {status}
            </span>
            {connected ? <span className="nt-pfc">{copy.pieceConnected}</span> : null}
          </div>
        </foreignObject>
      </g>
    );
    if (selected || effect) raised.push(group);
    else base.push(group);
    if (effect) {
      sparks.push(
        <Burst
          at={shape.centre}
          count={effect.landed ? 20 : effect.snap ? 12 : 7}
          delay={effect.delay + (effect.given ? 0.85 : 0.05)}
          hue={hue}
          key={`burst-${piece.pieceId}`}
        />
      );
    }
    if (selected) {
      sparks.push(
        // biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable
        <g
          aria-hidden="true"
          className="nt-eye"
          key={`eye-${piece.pieceId}`}
          transform={`translate(${(shape.x + shape.width - 26).toFixed(0)} ${(shape.y + 6).toFixed(0)})`}
        >
          <circle className="nt-ear" r="15" />
          <circle className="nt-ear e2" r="15" />
          <circle className="nt-eyebg" r="15" />
          <path className="nt-eyelid" d="M-9 0Q0-8 9 0Q0 8-9 0Z" />
          <circle className="nt-pupil" r="3.2" />
        </g>
      );
    }
    if (category && burstCategories.has(category.categoryId)) {
      sparks.push(
        <Burst
          at={shape.centre}
          count={9}
          delay={0.25 + hashUnit(piece.pieceId) * 0.5}
          hue={hue}
          key={`cat-${piece.pieceId}`}
        />
      );
    }
    if (burstAll) {
      sparks.push(
        <Burst
          at={shape.centre}
          count={12}
          delay={0.1 + hashUnit(piece.pieceId) * 0.9}
          hue={hue}
          key={`all-${piece.pieceId}`}
        />
      );
    }
  }

  const complete = (a: string | null, b: string | null) => {
    const left = a ? byId.get(a) : undefined;
    const right = b ? byId.get(b) : undefined;
    return Boolean(left && right && left.categoryId === right.categoryId);
  };
  const joined = (a: string | null, b: string | null) => {
    const left = a ? byId.get(a) : undefined;
    const right = b ? byId.get(b) : undefined;
    return Boolean(left && right && kindOf(left) === 'ok' && kindOf(right) === 'ok');
  };
  const mark = (position: 'front') => (
    // biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable
    <g aria-hidden="true" className={`nt-mark ${position}${done ? ' done' : ''}`}>
      <text x={geometry.viewWidth / 2} y={geometry.viewHeight / 2 - 8}>
        {markA}
      </text>
      <text x={geometry.viewWidth / 2} y={geometry.viewHeight / 2 + 56}>
        {markB}
      </text>
    </g>
  );

  return (
    <svg
      aria-label={interactive ? copy.puzzleLabel : undefined}
      aria-hidden={interactive ? undefined : true}
      className={reflowed ? 'nt-svg reflow' : 'nt-svg'}
      ref={svgRef}
      role={interactive ? 'group' : undefined}
      viewBox={`0 0 ${geometry.viewWidth} ${geometry.viewHeight}`}
    >
      <Filters />
      {base}
      {geometry.seams.map((seam) => (
        <path
          className={complete(seam.a, seam.b) ? `nt-seam${joined(seam.a, seam.b) ? ' joined' : ''}` : 'nt-bord'}
          d={seam.d}
          key={seam.d}
        />
      ))}
      {done ? mark('front') : null}
      {roads.map((road) => {
        const from = shapeOf.get(road.from);
        const to = shapeOf.get(road.to);
        if (!from || !to) return null;
        return (
          <g key={`${road.from}-${road.to}`}>
            <path className="nt-road" d={roadPath(from.centre, to.centre)} />
            <circle className="nt-dot" cx={to.centre[0]} cy={to.centre[1]} r="5" />
          </g>
        );
      })}
      {raised}
      {sparks}
    </svg>
  );
}
