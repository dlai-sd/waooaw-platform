'use client';

// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R007, WC201-R009
// Implements: architecture/reference/ux/customer-portal-layout-amendment.md L5
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';

export type Section = {
  id: string;
  label: string;
  /** Shown only when the platform supplies it, for example "2 of 4". Never computed here. */
  count?: string;
  content: ReactNode;
};

export type SectionLayout = 'auto' | 'top' | 'left';
type Shown = 'top' | 'left' | 'select';

// The width a left column needs beside it: the column, a gap and room for a page of fields.
const LEFT_MIN_WIDTH = 760;
const SELECT_MAX_WIDTH = 520;
const LEFT_MIN_SECTIONS = 5;

export function chooseLayout(layout: SectionLayout, width: number, sections: number): Shown {
  // Unknown width (before measuring) shows the safe top row.
  if (width > 0 && width < SELECT_MAX_WIDTH) return 'select';
  if (layout === 'top') return 'top';
  if (layout === 'left') return width === 0 || width >= LEFT_MIN_WIDTH ? 'left' : 'top';
  return sections >= LEFT_MIN_SECTIONS && width >= LEFT_MIN_WIDTH ? 'left' : 'top';
}

// One long page becomes a few short ones. Every section stays mounted, so nothing typed is lost between sections, and the
// page never scrolls sideways: a narrow space turns the tabs into a select.
export function SectionTabs({
  idPrefix,
  label,
  layout = 'auto',
  pickerLabel,
  sections,
}: {
  idPrefix: string;
  label: string;
  layout?: SectionLayout;
  pickerLabel: string;
  sections: Section[];
}) {
  const [active, setActive] = useState(sections[0]?.id);
  const [width, setWidth] = useState(0);
  const holder = useRef<HTMLDivElement>(null);
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);

  useEffect(() => {
    const element = holder.current;
    if (!element || typeof ResizeObserver === 'undefined') return;
    const watcher = new ResizeObserver((entries) => setWidth(Math.round(entries[0]?.contentRect.width ?? 0)));
    watcher.observe(element);
    return () => watcher.disconnect();
  }, []);

  const shown = chooseLayout(layout, width, sections.length);
  const index = Math.max(
    0,
    sections.findIndex((section) => section.id === active)
  );

  function move(event: KeyboardEvent, current: number) {
    const vertical = shown === 'left';
    const last = sections.length - 1;
    let next: number | null = null;
    if (event.key === (vertical ? 'ArrowDown' : 'ArrowRight')) next = current === last ? 0 : current + 1;
    else if (event.key === (vertical ? 'ArrowUp' : 'ArrowLeft')) next = current === 0 ? last : current - 1;
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = last;
    if (next === null) return;
    event.preventDefault();
    setActive(sections[next].id);
    tabs.current[next]?.focus();
  }

  return (
    <div className="section-tabs" data-layout={shown} ref={holder}>
      {shown === 'select' ? (
        <div className="section-picker">
          <label htmlFor={`${idPrefix}-picker`}>{pickerLabel}</label>
          <select
            id={`${idPrefix}-picker`}
            onChange={(event) => setActive(event.target.value)}
            value={sections[index]?.id}
          >
            {sections.map((section) => (
              <option key={section.id} value={section.id}>
                {section.label}
                {section.count ? ` (${section.count})` : ''}
              </option>
            ))}
          </select>
        </div>
      ) : (
        <div
          aria-label={label}
          aria-orientation={shown === 'left' ? 'vertical' : 'horizontal'}
          className="section-tabs-list"
          role="tablist"
        >
          {sections.map((section, position) => {
            const selected = position === index;
            return (
              <button
                aria-controls={`${idPrefix}-panel-${section.id}`}
                aria-selected={selected}
                className="section-tab"
                id={`${idPrefix}-tab-${section.id}`}
                key={section.id}
                onClick={() => setActive(section.id)}
                onKeyDown={(event) => move(event, position)}
                ref={(element) => {
                  tabs.current[position] = element;
                }}
                role="tab"
                tabIndex={selected ? 0 : -1}
                type="button"
              >
                <span>{section.label}</span>
                {section.count ? <small>{section.count}</small> : null}
              </button>
            );
          })}
        </div>
      )}
      <div className="section-tabs-panels">
        {sections.map((section, position) => (
          <section
            aria-labelledby={shown === 'select' ? undefined : `${idPrefix}-tab-${section.id}`}
            aria-label={shown === 'select' ? section.label : undefined}
            className="section-panel"
            hidden={position !== index}
            id={`${idPrefix}-panel-${section.id}`}
            key={section.id}
            role={shown === 'select' ? 'region' : 'tabpanel'}
          >
            {section.content}
          </section>
        ))}
      </div>
    </div>
  );
}
