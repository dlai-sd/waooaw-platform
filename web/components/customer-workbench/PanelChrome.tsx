'use client';

// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R006, R008, R009, R013, R014
// Constitutional basis: C-001, C-042, C-063
// The three pieces the conversation dock shows around the platform conversation: the stage rail, the agent's opening
// (Goal, Plan, Now) and the section row above the text box.

import { useEffect, useRef, useState, type FormEvent } from 'react';
import type { LayerView } from '@/lib/agent-operation';
import type { Brief, SectionDef, SectionKey, StageNo, WbPage } from '@/lib/workbench/types';

const STAGES: { no: StageNo; short: string; full: string }[] = [
  { no: 1, short: 'Know', full: 'Get to know my business' },
  { no: 2, short: 'Goals', full: 'Set my goals' },
  { no: 3, short: 'Run', full: 'Run and improve' },
];

export function StageRail({
  stage,
  profileLocked,
  reason,
  onStage,
}: {
  stage: StageNo;
  profileLocked: boolean;
  reason: string;
  onStage: (stage: StageNo) => void;
}) {
  return (
    <div className="wb-rail">
      {STAGES.map((entry) => {
        const locked = !profileLocked && entry.no > 1;
        return (
          <button
            aria-current={stage === entry.no ? 'true' : undefined}
            aria-disabled={locked ? 'true' : undefined}
            aria-label={locked ? `${entry.full}. ${reason}` : entry.full}
            className="wb-rail-btn"
            key={entry.no}
            onClick={() => (locked ? onStage(1) : onStage(entry.no))}
            title={locked ? reason : entry.full}
            type="button"
          >
            <span className="wb-rail-num">{entry.no}</span>
            <span className="wb-rail-label">{entry.short}</span>
          </button>
        );
      })}
    </div>
  );
}

export function BriefBlock({
  brief,
  openPageId,
  canApproveAll,
  onOpen,
  onApproveAll,
}: {
  brief: Brief;
  openPageId: string | null;
  canApproveAll: boolean;
  onOpen: (pageId: string) => void;
  onApproveAll: () => void;
}) {
  const lines: [string, string, string][] = [
    ['Goal', brief.goal, 'wb-brief-goal'],
    ['Plan', brief.plan, 'wb-brief-plan'],
    ['Now', brief.now, 'wb-brief-now'],
  ];
  const actionLabel =
    brief.actionPageId && brief.actionPageId === openPageId
      ? 'Check and approve this item →'
      : brief.actionLabel
        ? `Open: ${brief.actionLabel} →`
        : null;
  return (
    <div className="wb-brief">
      {lines.map(([key, text, className]) => (
        <p className={`wb-brief-line ${className}`} key={key}>
          <span className="wb-brief-key">{key}</span> {text}
        </p>
      ))}
      {actionLabel && brief.actionPageId ? (
        <button className="wb-link" onClick={() => brief.actionPageId && onOpen(brief.actionPageId)} type="button">
          {actionLabel}
        </button>
      ) : null}
      {canApproveAll ? (
        <button className="wb-link" onClick={onApproveAll} type="button">
          Check and approve all my suggestions
        </button>
      ) : null}
    </div>
  );
}

type RowProps = {
  sections: SectionDef[];
  pages: WbPage[];
  menu: SectionKey | 'all' | null;
  selectedId: string | null;
  layers: LayerView[];
  statusRows: { label: string; value: string }[];
  onMenu: (menu: SectionKey | 'all' | null) => void;
  onOpen: (pageId: string) => void;
  onToggleLayer: (layer: LayerView) => void;
  onAddEvent: (name: string, day: number) => void;
  onApprovePosts: () => void;
};

const stateText = (page: WbPage) =>
  page.state === 'locked' ? '✓ locked' : page.state === 'report' ? 'read only' : 'draft';

function AddEvent({ onAdd }: { onAdd: (name: string, day: number) => void }) {
  const [name, setName] = useState('');
  const [day, setDay] = useState('');
  function submit(event: FormEvent) {
    event.preventDefault();
    const value = Number(day);
    if (name.trim() && value >= 1 && value <= 31) {
      onAdd(name.trim(), value);
      setName('');
      setDay('');
    }
  }
  return (
    <form className="wb-add" onSubmit={submit}>
      <input
        aria-label="Event name"
        onChange={(event) => setName(event.target.value)}
        placeholder="Event name"
        required
        value={name}
      />
      <input
        aria-label="Day of the month"
        max={31}
        min={1}
        onChange={(event) => setDay(event.target.value)}
        placeholder="Day"
        required
        type="number"
        value={day}
      />
      <button className="wb-btn" type="submit">
        Add
      </button>
    </form>
  );
}

function SectionBody({ section, props }: { section: SectionDef; props: RowProps }) {
  const byId = new Map(props.pages.map((page) => [page.id, page]));
  return (
    <div className="wb-popup-body">
      {section.key === 'status'
        ? props.statusRows.map((row) => (
            <p className="wb-status-row" key={row.label}>
              <span>{row.label}</span>
              <span>{row.value}</span>
            </p>
          ))
        : null}
      {section.pageIds.map((id) => {
        const page = byId.get(id);
        if (!page) return null;
        return (
          <button
            aria-current={props.selectedId === id ? 'true' : undefined}
            className="wb-item"
            key={id}
            onClick={() => props.onOpen(id)}
            type="button"
          >
            <span className="wb-item-name">
              {page.kind === 'themeWeek'
                ? `Week ${(page.week ?? 0) + 1} · ${page.title}`
                : page.kind === 'themeMonth'
                  ? `Month · ${page.title}`
                  : page.file}
            </span>
            <span
              className={`wb-state wb-state-${page.state === 'locked' ? 'ok' : page.state === 'report' ? 'soft' : 'sug'}`}
            >
              {stateText(page)}
            </span>
          </button>
        );
      })}
      {section.pageIds.length === 0 && section.key !== 'status' ? (
        <p className="wb-hint">Nothing here yet. I will add it when it is ready.</p>
      ) : null}
      {section.key === 'events' ? (
        <div className="wb-tools">
          <AddEvent onAdd={props.onAddEvent} />
          <details className="wb-layers">
            <summary>
              What to include ({props.layers.filter((layer) => layer.on).length} of {props.layers.length})
            </summary>
            {props.layers.map((layer) => (
              <label key={layer.layerId}>
                <input checked={layer.on} onChange={() => props.onToggleLayer(layer)} type="checkbox" />
                {layer.label}
                {layer.sensitive ? <small> needs approval</small> : null}
              </label>
            ))}
          </details>
        </div>
      ) : null}
      {section.key === 'posts' && section.pageIds.length ? (
        <div className="wb-tools">
          <button className="wb-tool" onClick={props.onApprovePosts} type="button">
            Check and approve all posts
          </button>
        </div>
      ) : null}
    </div>
  );
}

// A menu icon, then one label and count per section, on the top line of the text box. A label opens its items upward.
export function SectionRow(props: RowProps) {
  const { sections, menu, onMenu } = props;
  const wrap = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!menu) return;
    const key = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onMenu(null);
    };
    const outside = (event: PointerEvent) => {
      if (
        wrap.current &&
        !wrap.current.contains(event.target as Node) &&
        !(event.target as HTMLElement).closest?.('.wb-popup')
      )
        onMenu(null);
    };
    document.addEventListener('keydown', key);
    document.addEventListener('pointerdown', outside);
    return () => {
      document.removeEventListener('keydown', key);
      document.removeEventListener('pointerdown', outside);
    };
  }, [menu, onMenu]);
  const open = menu === 'all' ? sections : sections.filter((section) => section.key === menu);
  return (
    <div className="wb-sections-wrap" ref={wrap}>
      {menu ? (
        <section aria-label="Section details" className="wb-popup">
          {open.map((section) => (
            <div key={section.key}>
              {menu === 'all' ? (
                <p className="wb-popup-title">
                  {section.label}
                  {section.summary ? ` · ${section.summary}` : ''}
                </p>
              ) : null}
              <SectionBody props={props} section={section} />
            </div>
          ))}
        </section>
      ) : null}
      <div className="wb-sections">
        <button
          aria-expanded={menu === 'all'}
          aria-label="All sections"
          className="wb-section-btn wb-section-menu"
          onClick={() => onMenu(menu === 'all' ? null : 'all')}
          type="button"
        >
          ☰
        </button>
        {sections.map((section) => (
          <button
            aria-expanded={menu === section.key}
            className="wb-section-btn wb-section-label"
            key={section.key}
            onClick={() => onMenu(menu === section.key ? null : section.key)}
            type="button"
          >
            {section.label}
            {section.summary ? <span className="wb-section-count"> {section.summary}</span> : null}
          </button>
        ))}
      </div>
    </div>
  );
}
