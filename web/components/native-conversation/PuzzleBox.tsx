'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { Brain } from 'lucide-react';
import { type CSSProperties, type KeyboardEvent, useMemo } from 'react';
import type { NativeCopy } from '@/lib/native-conversation/copy';
import { packCells } from '@/lib/puzzle/cells';
import type { DemoPiece, PuzzleData, PuzzlePiece } from '@/lib/puzzle/declaration';
import { buildGeometry } from '@/lib/puzzle/geometry';
import { PuzzleSvg } from './PuzzleSvg';

// The brain hovers over the board with a translucent halo. On the board the one thought line is the caption under it, so the brain
// carries no second line there; the box has no caption and keeps its own.
export function ThinkingBrain({ copy, line = true }: { copy: NativeCopy; line?: boolean }) {
  return (
    // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
    <div aria-label={copy.brainLabel} className="nt-brain" role="status">
      <i className="nt-scan" />
      <div className="nt-br">
        <Brain aria-hidden="true" size={78} strokeWidth={1.4} />
        <b />
        <b />
        <b />
      </div>
      {line ? <span className="nt-think">{copy.thinking}</span> : null}
    </div>
  );
}

// A satin ribbon: slightly wavy edges, a soft sheen and folds, drawn twice so each half can fall away when it is cut.
function Ribbon({ half }: { half: 'a' | 'b' }) {
  const w = 46;
  const h = 600;
  const edge = (x: number, phase: number) => {
    const points: string[] = [];
    for (let y = 0; y <= h; y += 20) points.push(`${(x + 1.7 * Math.sin(y / 46 + phase)).toFixed(1)} ${y}`);
    return points;
  };
  const d = `M${edge(4, 0).join(' L')} L${edge(w - 4, 0.9)
    .reverse()
    .join(' L')} Z`;
  return (
    <svg aria-hidden="true" className={`nt-rb ${half}`} preserveAspectRatio="none" viewBox={`0 0 ${w} ${h}`}>
      <path className="nt-rb-fill" d={d} />
      {[70, 220, 380, 540].map((y) => (
        <ellipse className="nt-rb-fold" cx="23" cy={y} key={y} rx="26" ry="16" />
      ))}
      <path className="nt-rb-sheen" d="M17 0C21 150 13 300 19 600" />
      <path className="nt-rb-sheen soft" d="M31 0C28 170 34 330 29 600" />
    </svg>
  );
}

function Bow() {
  return (
    <svg aria-hidden="true" className="nt-bow" viewBox="0 0 150 112">
      <path className="nt-bw-tail" d="M66 62L40 108L54 101L61 110L80 66Z" />
      <path className="nt-bw-tail" d="M84 62L110 108L96 101L89 110L70 66Z" />
      <path className="nt-bw-loop" d="M75 58C52 12 6 10 8 44C10 78 52 76 75 61Z" />
      <path className="nt-bw-shade" d="M75 58C56 32 26 30 27 46C29 62 56 64 75 60Z" />
      <path className="nt-bw-loop" d="M75 58C98 12 144 10 142 44C140 78 98 76 75 61Z" />
      <path className="nt-bw-shade" d="M75 58C94 32 124 30 123 46C121 62 94 64 75 60Z" />
      <path className="nt-bw-hi" d="M18 30C30 20 46 22 58 38" />
      <path className="nt-bw-hi" d="M132 30C120 20 104 22 92 38" />
      <ellipse className="nt-bw-loop" cx="75" cy="60" rx="13" ry="12" />
      <path className="nt-bw-hi" d="M69 55C72 51 78 51 81 55" />
    </svg>
  );
}

const DEMO_METRICS = { W: 124, H: 80, PAD: 18, keyPrefix: 'd' };

// A small loop that shows how the puzzle works: pieces fly in and fit, one by one. It is drawn from the agent's own cover
// data, or from the first pieces when the pack declares none.
function Demo({ data }: { data: PuzzleData }) {
  const pieces: DemoPiece[] = useMemo(
    () =>
      data.cover?.demo?.length
        ? data.cover.demo.slice(0, 6)
        : data.pieces.slice(0, 6).map((piece, index) => ({
            label: piece.label,
            value: '',
            hueIndex: data.categories.find((category) => category.categoryId === piece.categoryId)?.hueIndex ?? 1,
            col: index % 2,
            row: Math.floor(index / 2),
          })),
    [data]
  );
  const geometry = useMemo(
    () =>
      buildGeometry(
        packCells(
          pieces.map((piece, index) => ({
            pieceId: `d${index}`,
            categoryId: 'demo',
            layout: { col: piece.col, row: piece.row },
          })),
          2
        ),
        2,
        DEMO_METRICS
      ),
    [pieces]
  );
  const fromX = [-220, 220, -240, 240, -220, 220];
  const fromY = [-130, -150, 0, 10, 150, 160];
  return (
    <svg aria-hidden="true" className="nt-demo" viewBox={`0 0 ${geometry.viewWidth} ${geometry.viewHeight}`}>
      {geometry.shapes.map((shape, index) => {
        const piece = pieces[index];
        const style = {
          '--i': index,
          '--fx': `${fromX[index % 6]}px`,
          '--fy': `${fromY[index % 6]}px`,
          '--fr': `${(index % 2 ? 1 : -1) * (14 + index * 3)}deg`,
          '--h': `var(--color-puzzle-${piece.hueIndex})`,
        } as CSSProperties;
        const [cx, cy] = shape.centre;
        return (
          <g className="nt-dp" key={shape.pieceId} style={style}>
            <path d={shape.path} />
            <circle className="nt-dr" cx={cx} cy={cy} r="10" />
            <text className="nt-dl" x={cx} y={cy - 4}>
              {piece.label}
            </text>
            <text className="nt-dv" x={cx} y={cy + 14}>
              {piece.value}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

type Props = {
  data: PuzzleData;
  copy: NativeCopy;
  cutting: boolean;
  thinking: boolean;
  onBegin: () => void;
};

// The box: the puzzle waits underneath, the lid carries the invitation, and a ribbon is cut when the first note arrives.
export function PuzzleBox({ data, copy, cutting, thinking, onBegin }: Props) {
  const waiting: PuzzlePiece[] = useMemo(
    () => data.pieces.map((piece) => ({ ...piece, state: 'WAIT' as const, value: '' })),
    [data.pieces]
  );
  const begin = (event: KeyboardEvent<HTMLElement>) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      onBegin();
    }
  };
  const none = useMemo(() => new Set<string>(), []);
  const noFresh = useMemo(() => new Map(), []);
  return (
    <div className="nt-boxfit">
      {thinking ? <ThinkingBrain copy={copy} /> : null}
      <div
        aria-describedby="nt-box-note"
        aria-label={copy.boxLabel}
        className={`nt-box${cutting ? ' cut' : ''}`}
        onClick={onBegin}
        // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
        onKeyDown={begin}
        role="button"
        tabIndex={0}
      >
        <div className="nt-obj">
          <div className="nt-bodybox">
            <i className="nt-wall" />
          </div>
          <div className="nt-base">
            <PuzzleSvg
              burstAll={false}
              burstCategories={none}
              copy={copy}
              data={{ ...data, phase: 'COVER' }}
              foundIds={none}
              fresh={noFresh}
              interactive={false}
              pieces={waiting}
              roads={[]}
              selectedId={null}
            />
          </div>
          <div className="nt-lid">
            <div aria-hidden="true" className="nt-rib">
              <Ribbon half="a" />
              <Ribbon half="b" />
              <i className="nt-rh l" />
              <i className="nt-rh r" />
            </div>
            <div className="nt-demowrap">
              <Demo data={data} />
              <p className="nt-cap2">{data.cover?.howItWorks ?? copy.boxHowItWorks}</p>
            </div>
            <div className="nt-note" id="nt-box-note">
              <h2>{copy.boxTitle}</h2>
              <p className="nt-ask">{data.cover?.invitation ?? copy.boxInvitation}</p>
              {data.cover?.example ? <div className="nt-exbox">{data.cover.example}</div> : null}
              {data.cover?.pointers ? <p className="nt-why">{data.cover.pointers}</p> : null}
              <span className="nt-go">
                {copy.boxGo}
                <i />
              </span>
            </div>
            <Bow />
            <svg aria-hidden="true" className="nt-sc" viewBox="0 0 40 24">
              <circle cx="8" cy="6" r="4" />
              <circle cx="8" cy="18" r="4" />
              <path d="M11 8l26 12M11 16L37 4" />
            </svg>
            <i className="nt-lip" />
          </div>
        </div>
      </div>
      <svg aria-hidden="true" className="nt-defs" height="0" width="0">
        <defs>
          <linearGradient id="ntrbg" x1="0" x2="1">
            <stop className="nt-rs0" offset="0" />
            <stop className="nt-rs1" offset=".22" />
            <stop className="nt-rs2" offset=".42" />
            <stop className="nt-rs1" offset=".62" />
            <stop className="nt-rs0" offset="1" />
          </linearGradient>
          <radialGradient id="ntrbf">
            <stop className="nt-fs0" offset="0" />
            <stop className="nt-fs1" offset="1" />
          </radialGradient>
          <linearGradient id="ntbwg" x1="0" x2="1" y1="0" y2="1">
            <stop className="nt-rs2" offset="0" />
            <stop className="nt-rs1" offset=".5" />
            <stop className="nt-rs0" offset="1" />
          </linearGradient>
          <linearGradient id="ntbwd" x1="0" x2="0" y1="0" y2="1">
            <stop className="nt-rs1" offset="0" />
            <stop className="nt-rs0" offset="1" />
          </linearGradient>
        </defs>
      </svg>
    </div>
  );
}
