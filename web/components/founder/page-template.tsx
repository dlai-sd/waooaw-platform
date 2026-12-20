// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-03, F-06, S-05
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import Link from 'next/link';
import type { ReactNode } from 'react';

// The one template of every Founder and admin page: one content width, one card, one table, one chip, one tab bar.
// Styles are in app/founder-pages.css and use the shared tokens only.

const slug = (text: string) =>
  text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');

export type FounderTab = { href: string; label: string; current?: boolean };

type PageProps = {
  title: string;
  /** One quiet note under the frame: how the page works, or what is needed to change it. */
  intro?: ReactNode;
  tabs?: readonly FounderTab[];
  tabsLabel?: string;
  /** Keeps the style hooks of a page family (for example pricing-admin) while the template owns width and spacing. */
  className?: string;
  children?: ReactNode;
};

export function FounderPage({ title, intro, tabs, tabsLabel = 'Sections', className, children }: PageProps) {
  const titleId = `founder-${slug(title)}-title`;
  return (
    <section aria-labelledby={titleId} className={`portal-page founder-page${className ? ` ${className}` : ''}`}>
      {/* The top frame shows the title and one line for every registered page; this heading shows only when it cannot. */}
      <header className="portal-heading founder-page-head">
        <h1 id={titleId}>{title}</h1>
      </header>
      {intro ? <p className="founder-page-intro">{intro}</p> : null}
      {tabs && tabs.length > 0 ? (
        <nav aria-label={tabsLabel} className="founder-tabs">
          <ul>
            {tabs.map((tab) => (
              <li key={tab.href}>
                <Link
                  aria-current={tab.current ? 'page' : undefined}
                  className={tab.current ? 'primary-command' : 'secondary-link'}
                  href={tab.href}
                >
                  {tab.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      ) : null}
      {children}
    </section>
  );
}

type CardProps = {
  title?: string;
  level?: 2 | 3;
  actions?: ReactNode;
  className?: string;
  children?: ReactNode;
};

export function FounderCard({ title, level = 2, actions, className, children }: CardProps) {
  const headingId = title ? `founder-card-${slug(title)}` : undefined;
  const Heading = level === 3 ? 'h3' : 'h2';
  return (
    <section aria-labelledby={headingId} className={`founder-card${className ? ` ${className}` : ''}`}>
      {title || actions ? (
        <div className="founder-card-head">
          {title ? <Heading id={headingId}>{title}</Heading> : <span />}
          {actions}
        </div>
      ) : null}
      {children}
    </section>
  );
}

// A table of any page, with one look: the table scrolls inside the card on a phone and never widens the page.
export function FounderTable({ label, children }: { label: string; children: ReactNode }) {
  return (
    <section aria-label={label} className="founder-table">
      {children}
    </section>
  );
}

export type ChipTone = 'ok' | 'muted' | 'attention' | 'info';

export function FounderChip({ tone = 'muted', children }: { tone?: ChipTone; children: ReactNode }) {
  return (
    <span className="status-label founder-chip" data-tone={tone}>
      {children}
    </span>
  );
}

type StatProps = {
  title: string;
  /** The number the card is about; null says it could not be read, never zero. */
  count: number | null;
  sentence: string;
  href: string;
  linkLabel: string;
  tone?: ChipTone;
};

// One overview card: a count, one plain sentence and a link.
export function FounderStat({ title, count, sentence, href, linkLabel, tone = 'muted' }: StatProps) {
  return (
    <li className="founder-stat" data-tone={tone}>
      <h3>{title}</h3>
      <p className="founder-stat-count">{count === null ? 'Not read' : count}</p>
      <p className="founder-stat-sentence">{sentence}</p>
      <Link className="secondary-link" href={href}>
        {linkLabel}
      </Link>
    </li>
  );
}

export function FounderStatGrid({ label, children }: { label: string; children: ReactNode }) {
  return (
    <ul aria-label={label} className="founder-stat-grid">
      {children}
    </ul>
  );
}
