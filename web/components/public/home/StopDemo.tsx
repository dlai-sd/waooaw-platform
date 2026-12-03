'use client';

// Implements: architecture/reference/ux/public-home-theme-amendment.md (A2); work-contracts/WC-193-public-home-page-midnight-template.md WC193-R002
// Constitutional basis: C-001 (Human Override), C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { useState } from 'react';
import type { HomeContent } from '@/lib/public-home-content';

// A demonstration only: it stops nothing. The real Emergency Stop lives inside the signed-in application.
export function StopDemo({ stop }: { stop: HomeContent['rules']['stop'] }) {
  const [paused, setPaused] = useState(false);
  return (
    <li className="pm-rule pm-rule-stop">
      <span aria-hidden="true" className="pm-icon">
        {'\u25a0'}
      </span>
      <div>
        <strong>{stop.title}</strong>
        <span>{paused ? stop.paused : stop.running}</span>
      </div>
      <button
        aria-checked={paused}
        aria-label={stop.switchLabel}
        className="pm-switch"
        onClick={() => setPaused((value) => !value)}
        role="switch"
        type="button"
      >
        <i />
      </button>
    </li>
  );
}
