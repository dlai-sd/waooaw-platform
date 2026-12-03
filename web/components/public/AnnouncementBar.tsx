'use client';

// Implements: architecture/reference/ux/wc-078-visual-experience-implementation-plan.md §10.2 (WC-02)
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { announcementCookieName } from '@/lib/announcement';

const storageKey = 'waooaw-announcement';

function rememberDismissal(revision: string) {
  document.cookie = `${announcementCookieName}=${encodeURIComponent(revision)}; Path=/; Max-Age=31536000; SameSite=Lax${location.protocol === 'https:' ? '; Secure' : ''}`;
}

export type PublicAnnouncement = Readonly<{
  enabled: boolean;
  headline: string;
  detail: string;
  ctaLabel: string;
  href: string;
  revision: string;
}>;

type Dismissal = Readonly<{ campaignRevision: string; dismissed: true }>;

function readDismissal(): Dismissal | null {
  try {
    const raw = window.localStorage.getItem(storageKey);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<Dismissal>;
    return parsed.dismissed === true && typeof parsed.campaignRevision === 'string'
      ? { campaignRevision: parsed.campaignRevision, dismissed: true }
      : null;
  } catch {
    return null;
  }
}

export function AnnouncementBar({
  announcement,
  initiallyDismissed = false,
}: {
  announcement: PublicAnnouncement;
  initiallyDismissed?: boolean;
}) {
  const active = announcement.enabled && announcement.headline.length > 0;
  const [dismissed, setDismissed] = useState(initiallyDismissed);
  const barRef = useRef<HTMLDivElement>(null);
  const visible = active && !dismissed;

  // The server already knows a dismissal from the cookie. Only a visitor who dismissed before the cookie existed is
  // migrated here, once; it reads no identity or consent state, only the campaign revision.
  useEffect(() => {
    if (!active) return;
    const earlier = readDismissal()?.campaignRevision === announcement.revision;
    if (earlier && !initiallyDismissed) rememberDismissal(announcement.revision);
    setDismissed(initiallyDismissed || earlier);
  }, [active, announcement.revision, initiallyDismissed]);

  useEffect(() => {
    function updateOffset() {
      document.documentElement.style.setProperty(
        '--announcement-offset',
        visible && barRef.current ? `${barRef.current.getBoundingClientRect().height}px` : '0px'
      );
    }
    updateOffset();
    if (!visible) return undefined;
    window.addEventListener('resize', updateOffset);
    return () => window.removeEventListener('resize', updateOffset);
  }, [visible]);

  if (!visible) return null;

  function dismiss() {
    window.localStorage.setItem(
      storageKey,
      JSON.stringify({ campaignRevision: announcement.revision, dismissed: true })
    );
    rememberDismissal(announcement.revision);
    setDismissed(true);
  }

  return (
    <section className="announcement-bar" ref={barRef} aria-label="Announcement">
      <p>
        <strong>{announcement.headline}</strong>
        <span> &mdash; {announcement.detail}</span>
        {announcement.href && announcement.ctaLabel ? (
          <a href={announcement.href}>
            {announcement.ctaLabel} <span aria-hidden="true">&rarr;</span>
          </a>
        ) : null}
      </p>
      <button aria-label="Dismiss announcement" className="announcement-dismiss" onClick={dismiss} type="button">
        <X aria-hidden="true" size={18} />
      </button>
    </section>
  );
}
