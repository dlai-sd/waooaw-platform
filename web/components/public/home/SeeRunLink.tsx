'use client';

// Implements: work-contracts/WC-193-public-home-page-midnight-template.md WC193-R002
// Constitutional basis: C-059 (Implementation Traceability)

import { heroTabEvent } from './HeroTabs';

export function SeeRunLink({ label }: { label: string }) {
  return (
    <button
      className="pm-inline-link"
      onClick={() => {
        window.dispatchEvent(new CustomEvent(heroTabEvent, { detail: 'run' }));
        document.getElementById('top')?.scrollIntoView({ behavior: 'smooth' });
      }}
      type="button"
    >
      {label} {'\u2191'}
    </button>
  );
}
