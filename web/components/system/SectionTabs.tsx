'use client';

// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R007, WC201-R009
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R007
// Implements: architecture/reference/ux/customer-portal-layout-choices-amendment.md M5
// Implements: architecture/reference/ux/customer-portal-layout-amendment.md L5
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R006
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { useLayoutChoice } from '@/components/shell/LayoutChoice';
import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';

export type Section = {
  id: string;
  label: string;
  /** Shown only when the platform supplies it, for example "2 of 4". Never computed here. */
  count?: string;
  content: ReactNode;
};

export type SectionLayout = 'auto' | 'top' | 'left';

/** Words for the step by step presentation. The counter holds {current} and {total}. Without them tabs are always shown. */
export type StepWords = { back: string; next: string; counter: string };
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
  stepWords,
}: {
  idPrefix: string;
  label: string;
  layout?: SectionLayout;
  pickerLabel: string;
  sections: Section[];
  stepWords?: StepWords;
}) {
  const stepByStep = useLayoutChoice().sections === 'steps' && stepWords !== undefined;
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

  if (stepByStep && stepWords) {
    const last = sections.length - 1;
    return (
      <div className="section-tabs" data-layout="steps" ref={holder}>
        <div className="section-steps-bar">
          <button disabled={index === 0} onClick={() => setActive(sections[index - 1].id)} type="button">
            {stepWords.back}
          </button>
          <p aria-live="polite">
            {stepWords.counter.replace('{current}', String(index + 1)).replace('{total}', String(sections.length))}
            {': '}
            <strong>{sections[index]?.label}</strong>
          </p>
          <span aria-hidden="true" className="section-steps-dots">
            {sections.map((section, position) => (
              <i data-current={position === index} key={section.id} />
            ))}
          </span>
          <button disabled={index === last} onClick={() => setActive(sections[index + 1].id)} type="button">
            {stepWords.next}
          </button>
        </div>
        <div className="section-tabs-panels">
          {sections.map((section, position) => (
            <section
              aria-label={section.label}
              className="section-panel"
              hidden={position !== index}
              id={`${idPrefix}-panel-${section.id}`}
              key={section.id}
            >
              {section.content}
            </section>
          ))}
        </div>
      </div>
    );
  }

  // The first paint has no measured width. On a wide page a long set of tabs is drawn at the side, so the CSS container query below draws
  // the side layout from the first paint (data-presume-left) and the later measurement changes nothing on screen (WC-222 R006).
  const presumeLeft = layout === 'auto' && sections.length >= LEFT_MIN_SECTIONS;

  return (
    <div className="section-tabs-host">
      <div className="section-tabs" data-layout={shown} data-presume-left={presumeLeft || undefined} ref={holder}>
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
    </div>
  );
}
