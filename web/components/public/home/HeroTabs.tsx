'use client';

// Implements: architecture/reference/ux/public-home-theme-amendment.md (A5, A6); work-contracts/WC-193-public-home-page-midnight-template.md WC193-R002, R004
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { useEffect, useId, useRef, useState } from 'react';
import type { HomeTab } from '@/lib/public-home-content';

export const heroTabEvent = 'waooaw:hero-tab';

export function HeroTabs({ label, tabs }: { label: string; tabs: readonly HomeTab[] }) {
  const baseId = useId();
  const [selected, setSelected] = useState(0);
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([]);

  useEffect(() => {
    const select = (event: Event) => {
      const index = tabs.findIndex((tab) => tab.id === (event as CustomEvent<string>).detail);
      if (index >= 0) setSelected(index);
    };
    window.addEventListener(heroTabEvent, select);
    return () => window.removeEventListener(heroTabEvent, select);
  }, [tabs]);

  function move(index: number) {
    const next = (index + tabs.length) % tabs.length;
    setSelected(next);
    tabRefs.current[next]?.focus();
  }

  return (
    <div className="pm-stage">
      <div aria-label={label} className="pm-tabs" role="tablist">
        {tabs.map((tab, index) => (
          <button
            aria-controls={`${baseId}-panel-${tab.id}`}
            aria-selected={selected === index}
            className="pm-tab"
            data-sector={tab.sector}
            id={`${baseId}-tab-${tab.id}`}
            key={tab.id}
            onClick={() => setSelected(index)}
            onKeyDown={(event) => {
              if (event.key === 'ArrowRight') move(index + 1);
              else if (event.key === 'ArrowLeft') move(index - 1);
              else if (event.key === 'Home') move(0);
              else if (event.key === 'End') move(tabs.length - 1);
              else return;
              event.preventDefault();
            }}
            ref={(node) => {
              tabRefs.current[index] = node;
            }}
            role="tab"
            tabIndex={selected === index ? 0 : -1}
            type="button"
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div className="pm-frame" data-sector={tabs[selected]?.sector}>
        {tabs.map((tab, index) => (
          <div
            aria-labelledby={`${baseId}-tab-${tab.id}`}
            className="pm-pane"
            hidden={selected !== index}
            id={`${baseId}-panel-${tab.id}`}
            key={tab.id}
            role="tabpanel"
          >
            {/* Both drawings are in the page; the theme CSS shows one, and the hidden one is never fetched. */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              {...({ fetchpriority: index === 0 ? 'high' : 'low' } as Record<string, string>)}
              alt={tab.image.alt}
              className="pm-img-dark"
              decoding="async"
              height={768}
              loading={index === 0 ? 'eager' : 'lazy'}
              sizes="(max-width: 1020px) 90vw, 420px"
              src={tab.image.src768}
              srcSet={`${tab.image.src448} 448w, ${tab.image.src768} 768w`}
              width={768}
            />
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              alt={tab.image.alt}
              className="pm-img-light"
              decoding="async"
              height={768}
              loading="lazy"
              sizes="(max-width: 1020px) 90vw, 420px"
              src={tab.image.light.src768}
              srcSet={`${tab.image.light.src448} 448w, ${tab.image.light.src768} 768w`}
              width={768}
            />
            <p className="pm-caption">
              <strong>{tab.title}</strong>
              {tab.line}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
