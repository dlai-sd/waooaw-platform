// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101
'use client';

import { isSafeAuthorizationUrl, navigateTo } from '@/components/connections/navigate';
import { connectionCall } from '@/lib/provider-connections-call';
import type { ConnectionStart } from '@/lib/provider-connections-client';
import { rememberConnecting } from './connected-pieces';

// Connecting our Google page is the delivered connection flow and no second one: POST /api/provider-connections/google/start answers
// { authorizationUrl }, the browser goes to Google's own allow screen, and the delivered callback route
// /api/provider-connections/google/callback finishes it. The state of the connection is read from the same delivered list
// (GET /api/provider-connections) and the list of what can be connected (GET /api/provider-connections/platforms). It is read-only,
// offered and never required: without it every screen still works on what is public.

export const GOOGLE_PLATFORM = 'google';
export const GOOGLE_SCOPE_GROUP = 'BUSINESS_PROFILE';
export const GOOGLE_MANAGE_HREF = '/connections';
const dismissedKey = 'waooaw:native:google-invitation-dismissed';

// unknown: not read yet or unreadable; none: not connected; connected: read-only access in place; repair: the access has to be given again.
export type GoogleLink = 'unknown' | 'none' | 'connected' | 'repair';
export type GoogleState = { link: GoogleLink; offered: boolean };
export type GoogleProblem = 'unavailable' | 'failed';
// card: the invitation in full; quiet: a single line with a link; connected and repair: the plain state; none: nothing to offer.
export type InvitationView = 'card' | 'quiet' | 'connected' | 'repair' | 'none';

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

// A revoked connection is no connection; one the provider no longer honours needs repair.
export function googleLinkOf(connections: unknown): GoogleLink {
  if (!Array.isArray(connections)) return 'unknown';
  const mine = connections.filter(
    (item) => isRecord(item) && item.provider === GOOGLE_PLATFORM && item.status !== 'REVOKED'
  );
  if (mine.some((item) => isRecord(item) && (item.status === 'CONNECTED' || item.status === 'EXPIRING')))
    return 'connected';
  if (mine.some((item) => isRecord(item) && item.status === 'NEEDS_REPAIR')) return 'repair';
  return 'none';
}

// The invitation is withheld only when the platform list says plainly that Google is not offered; a list that is not there says nothing.
export function googleOffered(platforms: unknown): boolean {
  if (!Array.isArray(platforms)) return true;
  const entry = platforms.find((item) => isRecord(item) && item.platform === GOOGLE_PLATFORM);
  return !isRecord(entry) || entry.offered !== false;
}

export async function loadGoogleState(): Promise<GoogleState> {
  try {
    const [connections, platforms] = await Promise.all([
      connectionCall<unknown>('GET', ''),
      connectionCall<unknown>('GET', '/platforms'),
    ]);
    return {
      link: connections.ok ? googleLinkOf(connections.data) : 'unknown',
      offered: platforms.ok ? googleOffered(platforms.data) : true,
    };
  } catch {
    return { link: 'unknown', offered: true };
  }
}

const UNAVAILABLE = new Set([
  'CONNECTION_NOT_OFFERED',
  'CONNECTION_PROVIDER_NOT_CONFIGURED',
  'CONNECTION_NOT_FOUND',
  'CONNECTION_CAPABILITY_MISSING',
]);

export async function startGoogleConnect(): Promise<{ ok: true } | { ok: false; problem: GoogleProblem }> {
  try {
    const started = await connectionCall<ConnectionStart>('POST', `/${GOOGLE_PLATFORM}/start`, {
      scopeGroup: GOOGLE_SCOPE_GROUP,
    });
    const url = started.ok ? started.data?.authorizationUrl : undefined;
    if (isSafeAuthorizationUrl(url)) {
      rememberConnecting();
      navigateTo(url);
      return { ok: true };
    }
    return {
      ok: false,
      problem: !started.ok && started.problem.code && UNAVAILABLE.has(started.problem.code) ? 'unavailable' : 'failed',
    };
  } catch {
    return { ok: false, problem: 'failed' };
  }
}

// "Not now" is kept for the session only: the next visit may invite once more, and the same session never does.
export function wasDismissed(): boolean {
  try {
    return window.sessionStorage.getItem(dismissedKey) === '1';
  } catch {
    return false;
  }
}

export function rememberDismissed(): void {
  try {
    window.sessionStorage.setItem(dismissedKey, '1');
  } catch {
    // Without storage the card simply stays until it is dismissed on this page.
  }
}

// Where the invitation shows in full: the first hello and the goals tab. Anywhere else, or after "Not now", it is one quiet line.
export function invitationView(input: {
  state: GoogleState;
  dismissed: boolean;
  asked: boolean;
  place: 'hello' | 'goals' | 'elsewhere';
}): InvitationView {
  const { state, dismissed, asked, place } = input;
  if (state.link === 'connected') return 'connected';
  if (!state.offered) return 'none';
  if (state.link === 'repair') return 'repair';
  if (asked) return 'card';
  return place !== 'elsewhere' && !dismissed ? 'card' : 'quiet';
}
