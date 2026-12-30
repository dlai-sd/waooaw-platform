'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S14 (ADD-21..24, R05-02..04, P05-A02)
// Constitutional basis: C-023, C-059, C-063

import { isIdempotencyKey } from '../envelope';

// The web side of a WhatsApp handoff. The server issues the link and the current subject/version; this module only
// compares what the link names with what the server says is current. It computes no score, price or state.
export type HandoffSubject = { relationshipId: string; subjectId: string; subjectVersion: string };

export type HandoffCurrent = {
  // Relationship ids the signed-in member is a participant of (from the authenticated session, never from a phone).
  memberRelationshipIds: readonly string[];
  subjectVersion: string;
  // Set when the server reports the named subject was replaced by a newer one.
  supersededBy?: { subjectId: string; subjectVersion: string };
};

export type HandoffDecision =
  | { kind: 'OPEN'; subject: HandoffSubject }
  | { kind: 'STALE'; currentSubjectVersion: string }
  | { kind: 'SUPERSEDED'; replacement: { subjectId: string; subjectVersion: string } }
  | { kind: 'FOREIGN' }
  | { kind: 'SIGNED_OUT' };

// Foreign is decided first so that nothing about another relationship, not even its staleness, is revealed.
export function decideHandoff(
  target: HandoffSubject,
  current: HandoffCurrent | null,
  signedIn: boolean
): HandoffDecision {
  if (!signedIn) return { kind: 'SIGNED_OUT' };
  if (!current || !current.memberRelationshipIds.includes(target.relationshipId)) return { kind: 'FOREIGN' };
  if (current.supersededBy) return { kind: 'SUPERSEDED', replacement: current.supersededBy };
  if (current.subjectVersion !== target.subjectVersion)
    return { kind: 'STALE', currentSubjectVersion: current.subjectVersion };
  return { kind: 'OPEN', subject: target };
}

const idPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export type HandoffLink = { relationshipId: string; reference: string };

// Accepts only `/relationships/{id}?handoff={opaque reference}`. Any other query field, credentials in the address or a
// fragment is refused: the link names a destination, never an identity, a phone number or a private fact.
export function parseHandoffLink(href: string, base = 'https://web.invalid'): HandoffLink | null {
  let url: URL;
  try {
    url = new URL(href, base);
  } catch {
    return null;
  }
  const match = /^\/relationships\/([^/]+)\/?$/.exec(url.pathname);
  if (!match || !idPattern.test(match[1]) || url.username || url.password || url.hash) return null;
  const names = Array.from(url.searchParams.keys());
  if (names.length !== 1 || names[0] !== 'handoff') return null;
  const reference = url.searchParams.get('handoff') ?? '';
  if (reference.length === 0 || reference.length > 128 || /\s/.test(reference)) return null;
  return { relationshipId: match[1].toLowerCase(), reference };
}

// A reply may be re-submitted only against a target that is still current, with a well-formed idempotency key.
export const canResubmit = (idempotencyKey: string, decision: HandoffDecision): boolean =>
  decision.kind === 'OPEN' && isIdempotencyKey(idempotencyKey);

// Redemption is the existing same-origin workbench proxy (`/api/relationships/{id}/workbench/handoffs/consume`), called
// by HandoffEntry. It answers with a purpose and context reference only, so the web cannot see a subject version.
export const HANDOFF_REDEMPTION_ROUTE_AVAILABLE = true;

// Maps the consume answer to a decision. The server answers 404 for an expired, used, wrong-participant or
// wrong-relationship link without saying which, so all of those are shown as FOREIGN and reveal nothing. STALE and
// SUPERSEDED cannot be told apart from that answer; they are not claimed. null means redemption itself was unavailable.
export function decisionFromRedemption(
  result: { ok: true; subject: HandoffSubject } | { ok: false; status: number }
): HandoffDecision | null {
  if (result.ok) return { kind: 'OPEN', subject: result.subject };
  if (result.status === 401) return { kind: 'SIGNED_OUT' };
  if (result.status === 400 || result.status === 403 || result.status === 404) return { kind: 'FOREIGN' };
  return null;
}
