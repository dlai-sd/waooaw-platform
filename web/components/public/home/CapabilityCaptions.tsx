'use client';

// Implements: architecture/reference/ux/public-home-theme-amendment.md (A7); work-contracts/WC-193-public-home-page-midnight-template.md WC193-R005
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { Pause, Play } from 'lucide-react';
import { useState } from 'react';
import type { HomeContent } from '@/lib/public-home-content';

export function CapabilityCaptions({ captions }: { captions: HomeContent['captions'] }) {
  const [paused, setPaused] = useState(false);
  return (
    <section aria-label={captions.regionLabel} className="pm-captions" data-paused={paused}>
      <div className="pm-wrap pm-captions-bar">
        <button
          aria-label={paused ? captions.resume : captions.pause}
          aria-pressed={paused}
          className="pm-icon-button"
          onClick={() => setPaused((value) => !value)}
          type="button"
        >
          {paused ? <Play aria-hidden="true" size={18} /> : <Pause aria-hidden="true" size={18} />}
        </button>
        <ul className="pm-visually-hidden">
          {captions.groups.map((group) => (
            <li key={group.sector}>
              {group.label}: {group.items.join(', ')}
            </li>
          ))}
        </ul>
        <div aria-hidden="true" className="pm-captions-window">
          <div className="pm-captions-track">
            {['first', 'second'].flatMap((copy) =>
              captions.groups.map((group) => (
                <p className="pm-caption-group" data-sector={group.sector} key={`${copy}-${group.sector}`}>
                  <b>{group.label}</b>
                  {group.items.map((item) => (
                    <span key={item}>{item}</span>
                  ))}
                </p>
              ))
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
