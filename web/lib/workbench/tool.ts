'use client';

// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R013
// Constitutional basis: C-001, C-042, C-059, C-063
// The four workbench tools live in the top bar and open their work area on the left of the page. The chosen tool is kept
// in the address (?tool=...) so the bar and the page agree without a server round trip, and the conversation panel,
// which is mounted once for the whole shell, is never reloaded when the tool changes.

import { useSyncExternalStore } from 'react';

export type WorkTool = 'who' | 'business' | 'goals' | 'tune';

export const WORK_TOOLS: { id: WorkTool; label: string }[] = [
  { id: 'who', label: 'Who am I' },
  { id: 'business', label: 'Our Business' },
  { id: 'goals', label: 'Set My Goals' },
  { id: 'tune', label: 'Tune my performance' },
];

const CHANGED = 'waooaw:work-tool';

const isTool = (value: string | null): value is WorkTool => WORK_TOOLS.some((tool) => tool.id === value);

export function readWorkTool(): WorkTool | null {
  const value = new URLSearchParams(window.location.search).get('tool');
  return isTool(value) ? value : null;
}

export function setWorkTool(tool: WorkTool): void {
  const url = new URL(window.location.href);
  if (url.searchParams.get('tool') === tool) return;
  url.searchParams.set('tool', tool);
  window.history.replaceState(window.history.state, '', url);
  window.dispatchEvent(new Event(CHANGED));
}

function subscribe(listener: () => void) {
  window.addEventListener(CHANGED, listener);
  window.addEventListener('popstate', listener);
  return () => {
    window.removeEventListener(CHANGED, listener);
    window.removeEventListener('popstate', listener);
  };
}

export function useWorkTool(): WorkTool | null {
  return useSyncExternalStore(subscribe, readWorkTool, () => null);
}
