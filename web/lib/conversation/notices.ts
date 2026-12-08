'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R011
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q3
// Constitutional basis: C-001, C-049 (Honest Limitation), C-059
// A short confirmation the professional posts in the conversation when something REALLY happened (an answer saved, a section
// completed, an account connected, a stage approved), even when the customer is not typing there. It is a notice of this
// visit: it is not a message from the platform's record, so it is never stored or counted. A celebration is only a picture of
// the event: no points, levels or invented figures.

export type NoticeKind = 'saved' | 'section' | 'connect' | 'stage' | 'all';
export type ConversationNotice = {
  id: string;
  kind: NoticeKind;
  text: string;
  action?: { label: string; run: () => void };
};

const NOTICE_EVENT = 'waooaw:conversation-notice';
const SETTING_EVENT = 'waooaw:celebrations';
const SETTING_KEY = 'waooaw:celebrations';
let counter = 0;

export const NOTICE_GLYPHS: Record<NoticeKind, string[]> = {
  saved: ['⭐'],
  section: ['🎉', '🌸'],
  connect: ['👏', '⭐'],
  stage: ['⭐', '👏'],
  all: ['🎉', '🌸', '❤️'],
};

export function postConversationNotice(notice: Omit<ConversationNotice, 'id'>): void {
  counter += 1;
  window.dispatchEvent(
    new CustomEvent<ConversationNotice>(NOTICE_EVENT, { detail: { ...notice, id: `notice-${counter}` } })
  );
}

export function subscribeNotices(listener: (notice: ConversationNotice) => void): () => void {
  const handler = (event: Event) => listener((event as CustomEvent<ConversationNotice>).detail);
  window.addEventListener(NOTICE_EVENT, handler);
  return () => window.removeEventListener(NOTICE_EVENT, handler);
}

export function celebrationsOn(): boolean {
  try {
    return window.localStorage.getItem(SETTING_KEY) !== 'off';
  } catch {
    return true;
  }
}

export function setCelebrations(on: boolean): void {
  try {
    if (on) window.localStorage.removeItem(SETTING_KEY);
    else window.localStorage.setItem(SETTING_KEY, 'off');
  } catch {
    // The choice then lasts for this visit only.
  }
  window.dispatchEvent(new Event(SETTING_EVENT));
}

export function subscribeCelebrations(listener: () => void): () => void {
  window.addEventListener(SETTING_EVENT, listener);
  return () => window.removeEventListener(SETTING_EVENT, listener);
}

/** The system setting, the portal's saved reduce-motion choice and the shell flag all remove the animation. */
export function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined') return true;
  return (
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true ||
    document.documentElement.dataset.motionChoice === 'reduce' ||
    document.querySelector('.app-shell[data-reduce-motion="true"]') !== null
  );
}

const DRAFT_EVENT = 'waooaw:conversation-draft';

/** Opens the conversation and puts a request in its box. The customer reads it and sends it; nothing is sent for them. */
export function askInConversation(text: string): void {
  window.dispatchEvent(new CustomEvent('waooaw:open-conversation', { detail: {} }));
  window.dispatchEvent(new CustomEvent<string>(DRAFT_EVENT, { detail: text }));
}

export function subscribeDrafts(listener: (text: string) => void): () => void {
  const handler = (event: Event) => listener((event as CustomEvent<string>).detail);
  window.addEventListener(DRAFT_EVENT, handler);
  return () => window.removeEventListener(DRAFT_EVENT, handler);
}
