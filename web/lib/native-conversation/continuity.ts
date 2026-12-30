'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §5A (S04 induction continuity); EA-1 §4 (API05)
// Constitutional basis: C-001, C-059, C-101

// GET /api/relationships/{hireId}/trial-hire-continuity (proxy of employment/relationships/{id}/trial-hire-continuity, schemaVersion 1.0).
// The Business Platform reads its own trial link and carry-over records; this file only types and parses the answer. Nothing is carried,
// merged or computed here, and a hire with no trial is an empty continuity, not an error.

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown): string => (typeof value === 'string' ? value : '');

export type ContinuityLinkKind = 'TRIAL_CONVERSION' | 'RETURN_WITHIN_RETENTION' | '';
export type ContinuityPieceKind = 'PUZZLE' | 'PROFILE' | 'PLAN' | 'GOALS';

export type ContinuityLink = {
  kind: ContinuityLinkKind;
  linkedAt: string;
  sourceTrialId: string;
  trialRelationshipId: string;
};
export type CarriedItem = { kind: 'FACT' | 'PREVIEW' | 'LESSON'; ref: string; sourceTrialId: string };
// A piece the trial made, referenced (never copied) from the hire workspace, with where and when it was made.
export type ContinuityPiece = {
  kind: ContinuityPieceKind;
  outputId: string;
  declaredAt: string;
  sourceTrialId: string;
  sourceRelationshipId: string;
};

export type TrialHireContinuity = {
  // False while the Founder switch is off or the answer cannot be read: show nothing about continuity.
  available: boolean;
  trialHire: boolean;
  link: ContinuityLink | null;
  carried: CarriedItem[];
  pieces: ContinuityPiece[];
};

export const noContinuity: TrialHireContinuity = {
  available: false,
  trialHire: false,
  link: null,
  carried: [],
  pieces: [],
};

const linkKinds = new Set<string>(['TRIAL_CONVERSION', 'RETURN_WITHIN_RETENTION']);
const carriedKinds = new Set<string>(['FACT', 'PREVIEW', 'LESSON']);
const pieceKinds = new Set<string>(['PUZZLE', 'PROFILE', 'PLAN', 'GOALS']);

export function parseContinuity(json: unknown): TrialHireContinuity {
  if (!isRecord(json) || json.switchOn !== true) return noContinuity;
  const raw = isRecord(json.link) ? json.link : null;
  const link: ContinuityLink | null =
    raw && linkKinds.has(text(raw.kind))
      ? {
          kind: text(raw.kind) as ContinuityLinkKind,
          linkedAt: text(raw.linkedAt),
          sourceTrialId: text(raw.sourceTrialId),
          trialRelationshipId: text(raw.trialRelationshipId),
        }
      : null;
  const carried = (Array.isArray(json.carried) ? json.carried : []).flatMap((item): CarriedItem[] =>
    isRecord(item) && carriedKinds.has(text(item.kind)) && text(item.ref)
      ? [{ kind: text(item.kind) as CarriedItem['kind'], ref: text(item.ref), sourceTrialId: text(item.sourceTrialId) }]
      : []
  );
  const pieces = (Array.isArray(json.pieces) ? json.pieces : []).flatMap((item): ContinuityPiece[] =>
    isRecord(item) && pieceKinds.has(text(item.kind)) && text(item.outputId)
      ? [
          {
            kind: text(item.kind) as ContinuityPieceKind,
            outputId: text(item.outputId),
            declaredAt: text(item.declaredAt),
            sourceTrialId: text(item.sourceTrialId),
            sourceRelationshipId: text(item.sourceRelationshipId),
          },
        ]
      : []
  );
  return { available: true, trialHire: json.trialHire === true && link !== null, link, carried, pieces };
}

export const carriedOf = (continuity: TrialHireContinuity, kind: CarriedItem['kind']): CarriedItem[] =>
  continuity.carried.filter((item) => item.kind === kind);

export const pieceOf = (continuity: TrialHireContinuity, kind: ContinuityPieceKind): ContinuityPiece | null =>
  continuity.pieces.find((piece) => piece.kind === kind) ?? null;

// Never throws: an unreadable answer is "no continuity shown", which the page states as unavailable rather than as a pass.
export async function loadContinuity(
  relationshipId: string,
  fetcher: typeof fetch = fetch
): Promise<TrialHireContinuity> {
  try {
    const response = await fetcher(`/api/relationships/${encodeURIComponent(relationshipId)}/trial-hire-continuity`, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
    });
    return response.ok ? parseContinuity(await response.json()) : noContinuity;
  } catch {
    return noContinuity;
  }
}
