'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04 (R01, M02-A05, P02-A02, P02-A03, AR-02, ADD-39, ADD-40); §5A; EA-1 §4
// Constitutional basis: C-001, C-023, C-026, C-059, C-063

import type { Availability } from '@/lib/experience/availability';
import type {
  CarriedItem,
  ContinuityPiece,
  ContinuityPieceKind,
  TrialHireContinuity,
} from '@/lib/native-conversation/continuity';
import { parseOutputsResponse } from '@/lib/native-conversation/outputs';
import { readTrialStory } from '@/lib/native-conversation/trial';
import type { StoryData } from '@/lib/native-conversation/trial-outputs';
import type { OutputDeclaration, PuzzlePhase } from '@/lib/puzzle/declaration';

// Continuity is READ, never copied: the Business Platform says which pieces the trial made (references), and the trial's own
// outputs are read through the existing workspace outputs route for the trial relationship. That read works only while this
// participant is a member of that relationship; otherwise (expired, erased, not a member) the piece is shown as unavailable.
// Nothing is stored, merged or re-keyed here (ADD-39, ADD-40).

export type PieceRead = {
  piece: ContinuityPiece;
  // AVAILABLE only when the trial's declaration was actually read; anything else is not done and says so.
  availability: Extract<Availability, 'AVAILABLE' | 'UNKNOWN_INTERIM'>;
  declaration: OutputDeclaration | null;
  // The trial has made a newer one since the hire carried the reference; the newer one is what is shown.
  newer: boolean;
};

const unavailable = (piece: ContinuityPiece): PieceRead => ({
  piece,
  availability: 'UNKNOWN_INTERIM',
  declaration: null,
  newer: false,
});

async function readTrialOutputs(relationshipId: string, fetcher: typeof fetch): Promise<OutputDeclaration[] | null> {
  try {
    const response = await fetcher(`/api/relationships/${encodeURIComponent(relationshipId)}/workspace/outputs`, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
    });
    if (!response.ok) return null;
    const parsed = parseOutputsResponse(await response.json());
    return parsed?.switchOn ? parsed.outputs : null;
  } catch {
    return null;
  }
}

// One read for each trial relationship named; never throws.
export async function loadTrialPieces(
  continuity: TrialHireContinuity,
  fetcher: typeof fetch = fetch
): Promise<PieceRead[]> {
  const sources = [...new Set(continuity.pieces.map((piece) => piece.sourceRelationshipId).filter(Boolean))];
  const read = new Map<string, OutputDeclaration[] | null>();
  await Promise.all(sources.map(async (id) => read.set(id, await readTrialOutputs(id, fetcher))));
  return continuity.pieces.map((piece): PieceRead => {
    const outputs = read.get(piece.sourceRelationshipId);
    if (!outputs) return unavailable(piece);
    const exact = outputs.find((output) => output.outputId === piece.outputId);
    if (exact) return { piece, availability: 'AVAILABLE', declaration: exact, newer: false };
    const latest = outputs
      .filter((output) => output.componentKind === piece.kind)
      .sort((a, b) => (a.outputId < b.outputId ? 1 : -1))[0];
    return latest ? { piece, availability: 'AVAILABLE', declaration: latest, newer: true } : unavailable(piece);
  });
}

// The carried timeline is the trial's own "what we did together" story, read through the existing trial-story route of the trial relationship.
// Readable only while this participant belongs to that relationship; otherwise null, shown as unavailable and never as done.
export async function loadTrialTimeline(
  continuity: TrialHireContinuity,
  fetcher: typeof fetch = fetch
): Promise<StoryData | null> {
  const id = continuity.link?.trialRelationshipId;
  if (!id) return null;
  try {
    const response = await fetcher(`/api/relationships/${encodeURIComponent(id)}/trial-story`, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
    });
    return response.ok ? (readTrialStory(await response.json())?.story ?? null) : null;
  } catch {
    return null;
  }
}

// A subject the customer pointed at in free profiling stays available on the hire only through the lineage the Business Platform
// declared (a carried piece's outputId) and read through the trial's own membership-gated outputs route. A subject outside that
// lineage is not claimed here (null), so access is never widened.
export type PointedLineage = { state: 'AVAILABLE' | 'NEWER' | 'UNAVAILABLE'; kind: ContinuityPieceKind; label: string };

export function pointedLineage(
  point: { outputId: string; label: string } | null,
  reads: readonly PieceRead[]
): PointedLineage | null {
  const read = point ? reads.find((item) => item.piece.outputId === point.outputId) : undefined;
  if (!point || !read) return null;
  const state = read.availability !== 'AVAILABLE' ? 'UNAVAILABLE' : read.newer ? 'NEWER' : 'AVAILABLE';
  return { state, kind: read.piece.kind, label: point.label };
}

// A carried fact reference is stored as `key:provenance:evidenceRef`. The customer sees the fact's name and how we came to know
// it; the evidence reference is an internal pointer and is not shown (P02: no raw identifiers as customer tasks).
export type CarriedFact = { name: string; provenance: 'STATED' | 'INFERRED' | 'OTHER' };

export function readFact(item: CarriedItem): CarriedFact {
  const [key = '', provenance = ''] = item.ref.split(':');
  const name = key.replace(/[_-]+/g, ' ').trim();
  const how = provenance.trim().toUpperCase();
  return {
    name: name ? name.charAt(0).toUpperCase() + name.slice(1) : '',
    provenance: how === 'STATED' || how === 'INFERRED' ? how : 'OTHER',
  };
}

// One induction whenever the hire happens. The timing only picks the welcome's next-step line; it never starts a second flow.
export type HireTiming = 'BEFORE' | 'DURING' | 'AFTER' | 'UNKNOWN';
export const hireTiming = (phase: PuzzlePhase | null | undefined): HireTiming =>
  phase === 'COVER' ? 'BEFORE' : phase === 'OPEN' ? 'DURING' : phase === 'DONE' ? 'AFTER' : 'UNKNOWN';

// A confirmed tile is never asked again, wherever and whenever the hire happened.
export const mayAskAgain = (tile: { done: boolean }): boolean => !tile.done;

// The welcome plays once for a confirmed employment. The marker is kept in this browser only: no server record of the welcome
// exists, so a second device can show it once more (reported as a limitation, not hidden).
const welcomeKey = (relationshipId: string): string => `waooaw:xp:welcome:${relationshipId}`;

export function welcomeSeen(relationshipId: string, storage?: Pick<Storage, 'getItem'>): boolean {
  try {
    return (storage ?? window.localStorage).getItem(welcomeKey(relationshipId)) === '1';
  } catch {
    return false;
  }
}

export function markWelcomeSeen(relationshipId: string, storage?: Pick<Storage, 'setItem'>): void {
  try {
    (storage ?? window.localStorage).setItem(welcomeKey(relationshipId), '1');
  } catch {
    // Without storage the welcome is held for as long as the page is open.
  }
}

// Only an actual, confirmed employment is welcomed: a trial, free profiling or a payment still pending is not.
export const welcomeDue = (input: { employed: boolean; seen: boolean }): boolean => input.employed && !input.seen;

// The same reading the native workspace makes of "hired now": the page says so, or the trial's own status is CONVERTED.
export const isEmployed = (hired: boolean, facts: { status: { status: string } | null }): boolean =>
  hired || facts.status?.status === 'CONVERTED';
