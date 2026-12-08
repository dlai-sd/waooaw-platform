'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R010
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q3, Q4
// Constitutional basis: C-001 (Human Override), C-049 (Honest Limitation), C-059
// My monthly rhythm as a quest map: eight checkpoints on a winding road. At every checkpoint I prepare my work, you review
// and approve it, and your stamp lets me move on. The map only shows approvals that really exist: a checkpoint is stamped
// when its page was approved, waits when its page waits for you, and says "coming up" when the platform has no record for
// that stage yet. It never advances itself and has no sample play.

import {
  CalendarDays,
  Camera,
  ChartColumn,
  Check,
  Clock,
  Eye,
  FileText,
  Film,
  Lock,
  Send,
  Sparkles,
  Tag,
  Target,
  type LucideIcon,
} from 'lucide-react';
import { useState } from 'react';
import type { Approval } from '@/lib/workbench/experience';
import { fill, useExperienceCopy } from '@/lib/workbench/experience-copy';
import { ExpertAvatar } from './ExpertIdentity';
import { Chip } from './ExperienceParts';

const POSITIONS: [number, number][] = [
  [100, 100],
  [260, 100],
  [420, 100],
  [580, 100],
  [580, 280],
  [420, 280],
  [260, 280],
  [100, 280],
];
const PATH = 'M100 100H580C694 100 694 280 580 280H100';
// Distance along the road to each checkpoint: three straight 160 steps, the curved turn (about 278 long), then three more.
const TURN = 278;
const ALONG = [0, 160, 320, 480, 480 + TURN, 640 + TURN, 800 + TURN, 960 + TURN];
const ROAD_LENGTH = ALONG[7];
const ICONS: LucideIcon[] = [CalendarDays, Target, Tag, Film, Camera, Lock, Send, ChartColumn];
const GATE = 5;
const CHECKPOINT_KEYS = [
  ['checkpoint1', 'checkpoint1Body'],
  ['checkpoint2', 'checkpoint2Body'],
  ['checkpoint3', 'checkpoint3Body'],
  ['checkpoint4', 'checkpoint4Body'],
  ['checkpoint5', 'checkpoint5Body'],
  ['checkpoint6', 'checkpoint6Body'],
  ['checkpoint7', 'checkpoint7Body'],
  ['checkpoint8', 'checkpoint8Body'],
] as const;

export function QuestMap({
  approvals,
  canOpen,
  onOpen,
}: {
  approvals: Approval[];
  /** Which checkpoints have a page the customer can open to review. */
  canOpen: boolean[];
  onOpen: (index: number) => void;
}) {
  const copy = useExperienceCopy();
  const current = Math.max(
    0,
    approvals.findIndex((value) => value !== 'approved')
  );
  const reached = approvals.every((value) => value === 'approved') ? 7 : current;
  const [picked, setPicked] = useState<number | null>(null);
  const selected = picked ?? current;
  const approvedCount = approvals.filter((value) => value === 'approved').length;
  const [tokenX, tokenY] = POSITIONS[reached];
  const state = approvals[selected];
  const title = copy[CHECKPOINT_KEYS[selected][0]];
  const status =
    state === 'approved' ? (
      <Chip icon={<Check aria-hidden="true" size={14} />} tone="ok">
        {copy.cpApproved}
      </Chip>
    ) : state === 'waiting' ? (
      <Chip icon={<Clock aria-hidden="true" size={14} />} tone="wait">
        {copy.cpWaiting}
      </Chip>
    ) : (
      <Chip icon={<Clock aria-hidden="true" size={14} />} tone="idle">
        {copy.cpSoon}
      </Chip>
    );

  return (
    <div className="wx-tile wx-quest">
      <div className="wx-legend">
        <Chip icon={<Sparkles aria-hidden="true" size={14} />} tone="working">
          {copy.legendPrepare}
        </Chip>
        <span aria-hidden="true">→</span>
        <Chip icon={<Eye aria-hidden="true" size={14} />} tone="wait">
          {copy.legendReview}
        </Chip>
        <span aria-hidden="true">→</span>
        <Chip icon={<Check aria-hidden="true" size={14} />} tone="ok">
          {copy.legendApprove}
        </Chip>
        <span aria-hidden="true">→</span>
        <Chip tone="idle">{copy.legendMove}</Chip>
      </div>
      <svg
        aria-label={copy.questAria}
        className="wx-quest-svg"
        // biome-ignore lint/a11y/useSemanticElements: an SVG drawing is a group of checkpoints, not a fieldset
        role="group"
        viewBox="-50 46 830 334"
      >
        <title>{copy.questTitle}</title>
        <path className="wx-road" d={PATH} />
        <path className="wx-road-inner" d={PATH} />
        <path className="wx-road-back" d="M60 280C-34 280 -34 100 60 100" />
        <text className="wx-sub" textAnchor="end" transform="rotate(-90 -6 196)" x="-6" y="196">
          {copy.nextMonth}
        </text>
        <path className="wx-road-done" d={PATH} style={{ strokeDasharray: `${ALONG[reached]} ${ROAD_LENGTH}` }} />
        {POSITIONS.map(([x, y], index) => {
          const Icon = ICONS[index];
          const gate = index === GATE;
          const radius = gate ? 36 : 30;
          const badge = gate ? 28 : 24;
          const here = index === current && approvals[index] !== 'approved';
          return (
            <g
              aria-label={`${fill(copy.checkpointN, { n: index + 1, title: copy[CHECKPOINT_KEYS[index][0]] })}. ${
                approvals[index] === 'approved'
                  ? copy.cpApproved
                  : approvals[index] === 'waiting'
                    ? copy.cpWaiting
                    : copy.cpSoon
              }`}
              aria-pressed={index === selected}
              className="wx-node"
              data-current={here ? 'true' : 'false'}
              data-gate={gate ? 'true' : 'false'}
              data-selected={index === selected ? 'true' : 'false'}
              data-state={approvals[index]}
              key={CHECKPOINT_KEYS[index][0]}
              onClick={() => setPicked(index)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault();
                  setPicked(index);
                }
              }}
              // biome-ignore lint/a11y/useSemanticElements: an SVG group cannot be a button element
              role="button"
              tabIndex={0}
              transform={`translate(${x} ${y})`}
            >
              <circle className="wx-halo" r={radius + 14} />
              <circle className="wx-seal" r={radius + 7} />
              <circle className="wx-disc" r={radius} />
              <Icon aria-hidden="true" height={28} width={28} x={-14} y={-14} />
              <circle className="wx-badge" cx={badge} cy={-badge} r={11} />
              <text className="wx-badge-n" textAnchor="middle" x={badge} y={-badge + 4.5}>
                {index + 1}
              </text>
              {approvals[index] === 'waiting' ? (
                <g transform={`translate(${-badge - 2} ${-badge - 8})`}>
                  <circle className="wx-parcel" r={13} />
                  <FileText aria-hidden="true" height={16} width={16} x={-8} y={-8} />
                </g>
              ) : null}
              {approvals[index] === 'approved' ? (
                <g transform={`translate(${badge - 2} ${badge - 2})`}>
                  <circle className="wx-stamp" r={13} />
                  <Check aria-hidden="true" height={14} width={14} x={-7} y={-7} />
                </g>
              ) : null}
              <text className="wx-label" textAnchor="middle" y={radius + 28}>
                {copy[CHECKPOINT_KEYS[index][0]]}
              </text>
              {gate ? (
                <text className="wx-sub wx-gate" textAnchor="middle" y={radius + 46}>
                  {copy.gateOnly}
                </text>
              ) : null}
            </g>
          );
        })}
        <g className="wx-token" style={{ transform: `translate(${tokenX}px, ${tokenY}px)` }}>
          <foreignObject height="52" width="52" x="-26" y="-26">
            <ExpertAvatar size={48} />
          </foreignObject>
        </g>
      </svg>
      <output aria-live="polite" className="wx-stars">
        <span aria-hidden="true">
          {approvals.map((value, index) => (
            <i data-on={value === 'approved' ? 'true' : 'false'} key={CHECKPOINT_KEYS[index][0]}>
              ★
            </i>
          ))}
        </span>
        {fill(copy.questApproved, { n: approvedCount, total: approvals.length })}
      </output>
      <div aria-live="polite" className="wx-detail">
        <div className="wx-row">
          <h3>{fill(copy.checkpointN, { n: selected + 1, title })}</h3>
          {status}
        </div>
        <p>{copy[CHECKPOINT_KEYS[selected][1]]}</p>
        {state === 'soon' ? <p className="wx-note">{copy.cpSoonNote}</p> : null}
        {canOpen[selected] && state !== 'soon' ? (
          <button className="wx-button" onClick={() => onOpen(selected)} type="button">
            {copy.cpOpen}
          </button>
        ) : null}
        <p className="wx-note">{copy.questNote}</p>
      </div>
    </div>
  );
}
