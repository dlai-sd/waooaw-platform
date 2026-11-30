// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012
// Constitutional basis: C-023, C-049, C-059, C-063

import Link from 'next/link';
import type { ReactNode } from 'react';

const sections = [
  { href: '/admin/sales', label: 'Sales' },
  { href: '/admin/money', label: 'Money' },
  { href: '/admin/pricing/packages', label: 'Packages' },
  { href: '/admin/operations', label: 'Operations' },
] as const;

type Props = { current: '/admin/sales' | '/admin/money'; title: string; intro: string; children: ReactNode };

export function FounderPageFrame({ current, title, intro, children }: Props) {
  return (
    <section aria-labelledby="founder-title" className="portal-page pricing-admin">
      <header className="portal-heading">
        <p className="eyebrow">Founder</p>
        <h1 id="founder-title">{title}</h1>
        <p>{intro}</p>
        <nav aria-label="Founder screens">
          <ul className="pricing-tabs">
            {sections.map((section) => (
              <li key={section.href}>
                <Link
                  aria-current={section.href === current ? 'page' : undefined}
                  className={section.href === current ? 'primary-command' : 'secondary-link'}
                  href={section.href}
                >
                  {section.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      {children}
    </section>
  );
}
