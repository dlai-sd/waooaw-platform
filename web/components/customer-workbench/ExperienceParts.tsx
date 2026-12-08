'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R005, WC205-R007, WC205-R013
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q6
// Constitutional basis: C-042, C-049, C-059
// Parts shared by the repainted workbench pages: the progress ring, the tab list, the round-arrow step control (the one
// forward control of a page, so a page never shows two "next" actions), and the dashed flow arrow.

import { ArrowLeft, ArrowRight } from 'lucide-react';
import { useId, type KeyboardEvent, type ReactNode } from 'react';
import { fill, useExperienceCopy } from '@/lib/workbench/experience-copy';

export function ProgressRing({ percent, label, size = 84 }: { percent: number; label: string; size?: number }) {
  const value = Math.max(0, Math.min(100, Math.round(percent)));
  return (
    <div aria-label={label} className="wx-ring" role="img" style={{ inlineSize: size, blockSize: size }}>
      <svg aria-hidden="true" viewBox="0 0 36 36">
        <circle className="wx-ring-track" cx="18" cy="18" r="15.9155" />
        <circle
          className="wx-ring-bar"
          cx="18"
          cy="18"
          pathLength="100"
          r="15.9155"
          style={{ strokeDashoffset: 100 - value }}
        />
      </svg>
      <b>{value}%</b>
    </div>
  );
}

export type TabDef = { id: string; label: string; count?: string; tone?: 'ok' | 'part' | 'none' };

export function ExperienceTabs({
  tabs,
  current,
  label,
  onPick,
}: {
  tabs: TabDef[];
  current: string;
  label: string;
  onPick: (id: string, focus?: boolean) => void;
}) {
  const base = useId();
  function onKey(event: KeyboardEvent<HTMLDivElement>) {
    const index = tabs.findIndex((tab) => tab.id === current);
    const rtl = document.documentElement.dir === 'rtl';
    const forward = event.key === (rtl ? 'ArrowLeft' : 'ArrowRight');
    const backward = event.key === (rtl ? 'ArrowRight' : 'ArrowLeft');
    if (!forward && !backward) return;
    event.preventDefault();
    onPick(tabs[(index + (forward ? 1 : -1) + tabs.length) % tabs.length].id, true);
  }
  return (
    // biome-ignore lint/a11y/useSemanticElements: a tablist is the pattern for steps with a panel
    <div aria-label={label} className="wx-tabs" onKeyDown={onKey} role="tablist">
      {tabs.map((tab) => (
        <button
          aria-selected={tab.id === current}
          className="wx-tab"
          data-tab={tab.id}
          id={`${base}-${tab.id}`}
          key={tab.id}
          onClick={() => onPick(tab.id)}
          role="tab"
          tabIndex={tab.id === current ? 0 : -1}
          type="button"
        >
          {tab.tone ? <span aria-hidden="true" className="wx-dot" data-tone={tab.tone} /> : null}
          {tab.label}
          {tab.count ? <small>{tab.count}</small> : null}
        </button>
      ))}
    </div>
  );
}

/** The one forward control: round Back and Next arrows, progress dots and a position line. */
export function StepArrows({
  index,
  labels,
  onGo,
}: {
  index: number;
  labels: string[];
  onGo: (index: number) => void;
}) {
  const copy = useExperienceCopy();
  const total = labels.length;
  const previous = index > 0 ? labels[index - 1] : '';
  const next = index < total - 1 ? labels[index + 1] : '';
  return (
    <div className="wx-foot">
      <button
        aria-label={previous ? fill(copy.prevStepTo, { title: previous }) : copy.prevStep}
        className="wx-arrow"
        data-direction="back"
        disabled={index === 0}
        onClick={() => onGo(index - 1)}
        title={previous || undefined}
        type="button"
      >
        <ArrowLeft aria-hidden="true" size={22} />
      </button>
      <div className="wx-position">
        <span aria-hidden="true" className="wx-dots">
          {labels.map((label, position) => (
            <i data-state={position === index ? 'on' : position < index ? 'past' : 'next'} key={label} />
          ))}
        </span>
        <span>{fill(copy.stepOf, { n: index + 1, total, title: labels[index] })}</span>
      </div>
      <button
        aria-label={next ? fill(copy.nextStepTo, { title: next }) : copy.nextStep}
        className="wx-arrow"
        data-direction="forward"
        disabled={index === total - 1}
        onClick={() => onGo(index + 1)}
        title={next || undefined}
        type="button"
      >
        <ArrowRight aria-hidden="true" size={22} />
      </button>
    </div>
  );
}

export function FlowArrow() {
  return (
    <span aria-hidden="true" className="wx-flow-arrow">
      <svg aria-hidden="true" viewBox="0 0 64 28">
        <path className="wx-flow-line" d="M3 14h44" />
        <path className="wx-flow-head" d="M44 5l15 9-15 9z" />
      </svg>
    </span>
  );
}

export function Chip({
  tone,
  icon,
  children,
}: { tone: 'ok' | 'wait' | 'working' | 'idle'; icon?: ReactNode; children: ReactNode }) {
  return (
    <span className="wx-chip" data-tone={tone}>
      {icon}
      {children}
    </span>
  );
}
