'use client';

// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import Link from 'next/link';
import { useCallback, useEffect, useState } from 'react';
import { VIEW_AS_PAGE, VIEW_AS_PAGES, type ViewAsState, viewAsMinutesLeft } from '@/lib/view-as';
import './ViewAsBanner.css';

// Shown on every customer page while the Founder views as a customer: it names the customer (masked), says the page is read only and
// is the way out. It asks the site once; a person who is not viewing sees nothing, and a view that has ended removes itself.
export function ViewAsBanner() {
  const [view, setView] = useState<ViewAsState>({ viewing: false });
  const [leaving, setLeaving] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const response = await fetch('/api/view-as', {
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
        });
        if (!response?.ok) return;
        const state = (await response.json()) as Partial<ViewAsState> & { label?: unknown; expiresAt?: unknown };
        const live = state?.viewing === true && typeof state.label === 'string' && typeof state.expiresAt === 'string';
        if (active && live) {
          setView({ viewing: true, label: String(state.label), expiresAt: String(state.expiresAt) });
        }
      } catch {
        // Not viewing, or the site could not be asked: the page shows no banner.
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const expiresAt = view.viewing ? view.expiresAt : null;
  useEffect(() => {
    if (!expiresAt) return undefined;
    const wait = Math.max(0, Date.parse(expiresAt) - Date.now());
    const timer = window.setTimeout(() => window.location.assign(VIEW_AS_PAGE), wait);
    return () => window.clearTimeout(timer);
  }, [expiresAt]);

  const exit = useCallback(async () => {
    setLeaving(true);
    try {
      await fetch('/api/view-as', { method: 'DELETE', credentials: 'same-origin' });
    } finally {
      window.location.assign(VIEW_AS_PAGE);
    }
  }, []);

  if (!view.viewing) return null;
  const minutes = viewAsMinutesLeft(view.expiresAt, Date.now());
  return (
    <aside aria-label="Viewing as a customer" aria-live="polite" className="view-as-banner">
      <p>
        <strong>Viewing as {view.label}.</strong> Read only: nothing you do here changes this customer&apos;s account,
        and they are not told. Ends in {minutes} {minutes === 1 ? 'minute' : 'minutes'}.
      </p>
      <nav aria-label="Customer pages">
        <ul>
          {VIEW_AS_PAGES.map((page) => (
            <li key={page.href}>
              <Link className="secondary-link" href={page.href}>
                {page.label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      <button className="primary-command" disabled={leaving} onClick={exit} type="button">
        Exit view
      </button>
    </aside>
  );
}
