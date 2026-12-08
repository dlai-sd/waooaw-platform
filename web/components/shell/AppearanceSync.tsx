'use client';

// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R006, WC203-R007
// Implements: work-contracts/WC-204-demo-walk-defects-and-landing-polish.md WC204-R004
// Implements: architecture/reference/ux/customer-portal-appearance-account-amendment.md N1, N3, N4
// Constitutional basis: C-026 (Tenant Isolation), C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { useEffect, useRef, useState } from 'react';
import { resolveTheme } from '@/lib/preferences';
import {
  appearanceEvent,
  applyAppearance,
  parseAppearance,
  readCookieLook,
  serializeAppearance,
  writeAppearanceCookies,
  type SavedLook,
} from '@/lib/skin';
import { LookWelcome, type WelcomeMessages } from './LookWelcome';

const route = '/api/identity/appearance';
const saveDelayMs = 800;
// Set when a change has been made and not yet saved. A page load that comes first finds it and saves the browser's choice
// instead of taking the account's older value.
const pendingKey = 'waooaw:look-pending';

// Best effort on purpose: the cookies already work in this browser, so a failed read or save changes nothing the person
// sees and is not reported. keepalive lets a save outlive the page that sent it.
function send(appearance: string) {
  fetch(route, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ appearance }),
    keepalive: true,
  })
    .then((response) => {
      if (response.ok) localStorage.removeItem(pendingKey);
    })
    .catch(() => undefined);
}

const snapshot = (welcomed: boolean): SavedLook => ({ ...readCookieLook(document.cookie), welcomed });

// Keeps the person's look on the account. On arrival the account is the source of truth: a saved look is applied here,
// live, and written to this browser's cookies. An empty account receives this browser's choices once. After that every
// change is saved a moment after it is made. A person with no saved look is offered the short welcome once.
export function AppearanceSync({ messages }: { messages: WelcomeMessages }) {
  const [welcome, setWelcome] = useState(false);
  const ready = useRef(false);
  const applying = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout>>();
  const welcomed = useRef(false);

  useEffect(() => {
    let cancelled = false;
    fetch(route, { cache: 'no-store' })
      .then((response) => (response.ok ? response.json() : undefined))
      .then((body: { appearance?: unknown } | undefined) => {
        if (cancelled || !body || typeof body.appearance !== 'string') return;
        const saved = parseAppearance(body.appearance);
        if (localStorage.getItem(pendingKey)) {
          // A change made here has not reached the account yet, so it is newer than what the account holds.
          welcomed.current = saved?.welcomed ?? true;
          send(serializeAppearance(snapshot(welcomed.current)));
        } else if (saved) {
          welcomed.current = saved.welcomed;
          applying.current = true;
          const shell = document.querySelector<HTMLElement>('.app-shell[data-skin]');
          const theme = resolveTheme(document.documentElement.dataset.theme);
          if (shell) applyAppearance(shell, { ...saved, theme });
          writeAppearanceCookies(saved);
          window.dispatchEvent(new CustomEvent(appearanceEvent, { detail: saved }));
          applying.current = false;
        } else {
          const own = readCookieLook(document.cookie);
          if (own.chosen) {
            // Someone who already set a look in this browser has no need of a welcome.
            welcomed.current = true;
            send(serializeAppearance({ ...own, welcomed: true }));
          } else setWelcome(true);
        }
        ready.current = true;
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    function changed() {
      if (applying.current) return;
      localStorage.setItem(pendingKey, '1');
      if (!ready.current) return;
      clearTimeout(timer.current);
      timer.current = setTimeout(() => {
        timer.current = undefined;
        send(serializeAppearance(snapshot(welcomed.current)));
      }, saveDelayMs);
    }
    // A change followed at once by a reload or a close is sent now, not lost with the page.
    function flush() {
      if (timer.current === undefined) return;
      clearTimeout(timer.current);
      timer.current = undefined;
      send(serializeAppearance(snapshot(welcomed.current)));
    }
    window.addEventListener(appearanceEvent, changed);
    window.addEventListener('pagehide', flush);
    document.addEventListener('visibilitychange', flush);
    return () => {
      window.removeEventListener(appearanceEvent, changed);
      window.removeEventListener('pagehide', flush);
      document.removeEventListener('visibilitychange', flush);
      clearTimeout(timer.current);
    };
  }, []);

  function finishWelcome() {
    welcomed.current = true;
    setWelcome(false);
    clearTimeout(timer.current);
    timer.current = undefined;
    send(serializeAppearance(snapshot(welcomed.current)));
  }

  return welcome ? <LookWelcome messages={messages} onFinish={finishWelcome} /> : null;
}
