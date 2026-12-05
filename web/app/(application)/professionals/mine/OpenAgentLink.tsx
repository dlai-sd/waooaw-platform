'use client';

// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R004
// Constitutional basis: C-059 (Implementation Traceability)

import { ArrowRight, LoaderCircle } from 'lucide-react';
import Link from 'next/link';
import { useEffect, useState, type MouseEvent } from 'react';

// The next page is built on the server, so the click can feel dead. The first click shows a spinner and "Opening…", and
// further clicks are ignored until the page arrives (or ten seconds pass, so a failed navigation does not strand the button).
const PENDING_LIMIT_MS = 10_000;

export function OpenAgentLink({ href, label }: { href: string; label: string }) {
  const [opening, setOpening] = useState(false);
  useEffect(() => {
    if (!opening) return;
    const timer = setTimeout(() => setOpening(false), PENDING_LIMIT_MS);
    return () => clearTimeout(timer);
  }, [opening]);

  function onClick(event: MouseEvent<HTMLAnchorElement>) {
    if (opening) event.preventDefault();
    else setOpening(true);
  }

  return (
    <Link
      aria-busy={opening}
      aria-disabled={opening ? 'true' : undefined}
      className="primary-link"
      data-opening={opening ? 'true' : undefined}
      href={href}
      onClick={onClick}
      prefetch={false}
    >
      {opening ? (
        <>
          <LoaderCircle aria-hidden="true" className="spin" size={18} /> Opening…
        </>
      ) : (
        <>
          {label} <ArrowRight aria-hidden="true" size={18} />
        </>
      )}
    </Link>
  );
}
