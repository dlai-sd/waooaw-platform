// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09, S10 (WC232-R009, WC232-R010)
// Constitutional basis: C-023, C-059, C-063

import type { ItemView } from '@/lib/agent-operation';
import type { DecisionView, RealWorkArtifactItem, RealWorkTimeline, TimelineEvent } from '@/lib/api/real-work-types';

// Pure projections of records the server already holds. Nothing here computes a score, quote or date: it only decides
// what the existing facts may be called, and never lets a hint, a queue entry or a plan pass for a slot or a result.

export type ReviewCheck = { checkId: string; passed: boolean; detail: string };
export type MediaRef = { assetRef: string; aiGenerated: boolean };
export type PostFacts = {
  channel: string | null;
  format: string | null;
  tone: string | null;
  hashtags: string[];
  imageBrief: string | null;
  media: MediaRef[];
  aiGenerated: boolean;
  reviewChecks: ReviewCheck[];
  limitations: string[];
  planOnly: boolean;
  executorNeeded: { operation: string; pack: string } | null;
  theme: string | null;
  metric: string | null;
  evidence: { id: string; provenance: string; observedAt: string }[];
};

const record = (value: unknown): Record<string, unknown> =>
  value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : {};
const text = (value: unknown): string | null => (typeof value === 'string' && value.trim() ? value : null);
const list = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);
const strings = (value: unknown): string[] => list(value).filter((entry): entry is string => typeof entry === 'string');

// Reads a CALENDAR_POST_DRAFT payload defensively: a field that is absent stays absent and is never filled in.
export function postFacts(payload: unknown): PostFacts {
  const source = record(payload);
  const objective = record(record(source.plan).objective);
  const executor = record(source.executorNeeded);
  return {
    channel: text(source.channel),
    format: text(source.format),
    tone: text(source.tone),
    hashtags: strings(source.hashtags),
    imageBrief: text(source.imageBrief),
    media: list(source.media)
      .map(record)
      .map((media) => ({ ...media, assetRef: text(media.assetRef) ?? text(media.assetId) }))
      .filter((media) => media.assetRef !== null)
      .map((media) => ({
        assetRef: String(media.assetRef),
        aiGenerated: (media as { aiGenerated?: unknown }).aiGenerated === true,
      })),
    aiGenerated: source.aiGenerated === true,
    reviewChecks: list(source.reviewChecks)
      .map(record)
      .filter((check) => text(check.checkId) !== null)
      .map((check) => ({
        checkId: String(check.checkId),
        passed: check.passed === true,
        detail: text(check.detail) ?? '',
      })),
    limitations: strings(source.limitations),
    // Absent means unknown, and an unknown publish path is shown as plan only.
    planOnly: source.planOnly !== false,
    executorNeeded:
      text(executor.operation) && text(executor.pack)
        ? { operation: String(executor.operation), pack: String(executor.pack) }
        : null,
    theme: text(objective.theme),
    metric: text(objective.metric),
    evidence: list(source.evidence)
      .map(record)
      .filter((entry) => text(entry.id) !== null)
      .map((entry) => ({
        id: String(entry.id),
        provenance: text(entry.provenance) ?? 'UNKNOWN',
        observedAt: text(entry.observedAt) ?? '',
      })),
  };
}

export type Direction = {
  theme: string | null;
  palette: string[];
  narrative: string | null;
  tone: string | null;
  objective: string | null;
};

// The brief's direction (BP04-01..05). A facet the record does not hold stays null and is shown as not set.
export function directionOf(brief: ItemView | null): Direction {
  const payload = record(brief?.payload);
  const objective = record(record(payload.plan).objective);
  return {
    theme: text(payload.theme) ?? text(objective.theme),
    palette: strings(payload.palette),
    narrative: text(payload.narrative) ?? text(brief?.body),
    tone: text(payload.tone),
    objective: text(payload.objective) ?? text(objective.metric),
  };
}

export const isBrief = (item: ItemView) => item.kind === 'CAMPAIGN_BRIEF';
export const isContent = (item: ItemView) =>
  item.kind === 'CONTENT' || item.kind === 'MESSAGE_REPLY' || item.kind === 'MESSAGE_OUTBOUND' || item.kind === 'OFFER';

// A real slot exists only for a scheduled or published record; a date on anything else is a tentative hint (M04-A03-01).
export type Placement = 'SLOT' | 'TENTATIVE_HINT' | 'UNDATED';
export function placementOf(item: ItemView): Placement {
  if (!item.startDate) return 'UNDATED';
  return item.kind === 'SLOT' || item.state === 'SCHEDULED' || item.state === 'PUBLISHED' ? 'SLOT' : 'TENTATIVE_HINT';
}

export type CalendarMode = 'MONTH' | 'WEEK' | 'PLATFORMS' | 'STORYBOARD';

const day = (value: string | null | undefined) => (value ? value.slice(0, 10) : '');

export function groupForView(
  entries: readonly ItemView[],
  mode: CalendarMode,
  today: string
): { key: string; items: ItemView[] }[] {
  const sorted = [...entries].sort((left, right) =>
    (day(left.startDate) || '9999').localeCompare(day(right.startDate) || '9999')
  );
  const group = (source: ItemView[], keyOf: (item: ItemView) => string) => {
    const groups = new Map<string, ItemView[]>();
    for (const item of source) groups.set(keyOf(item), [...(groups.get(keyOf(item)) ?? []), item]);
    return [...groups].map(([key, items]) => ({ key, items }));
  };
  if (mode === 'PLATFORMS') return group(sorted, (item) => item.platformId ?? text(record(item.payload).channel) ?? '');
  if (mode === 'STORYBOARD')
    return [{ key: 'storyboard', items: sorted.filter((item) => isContent(item) || item.kind === 'PLAN_NODE') }];
  if (mode === 'WEEK') {
    const start = Date.parse(`${today}T00:00:00Z`);
    return group(
      sorted.filter((item) => {
        const when = Date.parse(`${day(item.startDate)}T00:00:00Z`);
        return when >= start && when < start + 7 * 86_400_000;
      }),
      (item) => day(item.startDate)
    );
  }
  return group(sorted, (item) => day(item.startDate));
}

// The artifact behind a calendar record, matched only on a reference the record itself carries; never guessed.
export function artifactFor(item: ItemView, items: readonly RealWorkArtifactItem[]): RealWorkArtifactItem | null {
  const refs = [item.sourceRef, text(record(item.payload).artifactId), text(record(item.payload).proposalId)];
  let current =
    items
      .filter((entry) => refs.includes(entry.artifact.artifactId))
      .sort((left, right) => right.artifact.version - left.artifact.version)[0] ?? null;
  // A reference to a version that has been replaced leads to the version that replaced it, so the calendar and the review
  // agree; a successor that has not replaced it yet is not shown in its place.
  const seen = new Set<string>();
  while (current && current.artifact.status === 'SUPERSEDED' && !seen.has(current.artifact.artifactId)) {
    seen.add(current.artifact.artifactId);
    const successor: RealWorkArtifactItem | undefined = items.find(
      (entry) => entry.artifact.supersedesArtifactId === current?.artifact.artifactId
    );
    if (!successor) break;
    current = successor;
  }
  return current;
}

// The versions of one artifact, newest first, joined by the supersedes link. A prior version stays readable (M04-A07-01).
export function versionChain(item: RealWorkArtifactItem, all: readonly RealWorkArtifactItem[]): RealWorkArtifactItem[] {
  const byId = new Map(all.map((entry) => [entry.artifact.artifactId, entry]));
  const chain: RealWorkArtifactItem[] = [];
  const seen = new Set<string>();
  for (let cursor: RealWorkArtifactItem | undefined = item; cursor && !seen.has(cursor.artifact.artifactId); ) {
    seen.add(cursor.artifact.artifactId);
    chain.push(cursor);
    cursor = cursor.artifact.supersedesArtifactId ? byId.get(cursor.artifact.supersedesArtifactId) : undefined;
  }
  return chain;
}

// An approval is bound to its own artifact id and digest, so one given to an older version never stands for a newer one
// (R06-02, M04-A07-02/03, AR-06-01). True when the older version was approved and the newer one is not.
export const staleApprovalOf = (older: RealWorkArtifactItem, newer: RealWorkArtifactItem): boolean =>
  older.artifact.digest !== newer.artifact.digest &&
  older.decisions.approval !== null &&
  newer.decisions.approval === null;

export type VersionDifference = { field: string; before: string; after: string };

export function compareVersions(before: RealWorkArtifactItem, after: RealWorkArtifactItem): VersionDifference[] {
  const differences: VersionDifference[] = [];
  const add = (field: string, left: unknown, right: unknown) => {
    const a = typeof left === 'string' ? left : JSON.stringify(left ?? null);
    const b = typeof right === 'string' ? right : JSON.stringify(right ?? null);
    if (a !== b) differences.push({ field, before: a, after: b });
  };
  add('summary', before.artifact.plainLanguageSummary, after.artifact.plainLanguageSummary);
  add('limitations', before.artifact.limitations, after.artifact.limitations);
  add('authority', before.artifact.authorityBoundary ?? null, after.artifact.authorityBoundary ?? null);
  const left = record(before.artifact.content);
  const right = record(after.artifact.content);
  for (const field of new Set([...Object.keys(left), ...Object.keys(right)])) add(field, left[field], right[field]);
  return differences;
}

export type MediaState =
  | { kind: 'BRIEF_ONLY'; brief: string | null }
  | { kind: 'PREVIEW_UNAVAILABLE'; assetRef: string; aiGenerated: boolean };

// The only picture read is the authorised owner read (artifact-bound, digest-checked, streamed); a reference is never turned into a URL
// here, and until that read succeeds the preview is marked unavailable.
export function mediaStates(facts: PostFacts): MediaState[] {
  if (facts.media.length === 0) return [{ kind: 'BRIEF_ONLY', brief: facts.imageBrief }];
  return facts.media.map((media) => ({
    kind: 'PREVIEW_UNAVAILABLE',
    assetRef: media.assetRef,
    aiGenerated: media.aiGenerated,
  }));
}

export const isMotionFormat = (format: string | null) => format === 'reel' || format === 'story';

export type DecisionStage =
  | 'SUPERSEDED'
  | 'NOT_REVIEWABLE'
  | 'NEEDS_APPROVAL'
  | 'APPROVAL_EXPIRED'
  | 'NEEDS_SCOPE'
  | 'SCOPE_EXPIRED'
  | 'SCOPE_STALE'
  | 'READY';

// Where an artifact stands on its two distinct owner acts. The server's blockedReason is the authority; this only names it.
export function decisionStage(item: RealWorkArtifactItem): DecisionStage {
  const { artifact, decisions } = item;
  if (artifact.status === 'SUPERSEDED') return 'SUPERSEDED';
  if (decisions.blockedReason === 'APPROVAL_EXPIRED') return 'APPROVAL_EXPIRED';
  if (decisions.blockedReason === 'SCOPE_CONFIRMATION_EXPIRED') return 'SCOPE_EXPIRED';
  if (decisions.blockedReason === 'SCOPE_CONFIRMATION_STALE') return 'SCOPE_STALE';
  if (decisions.approval === null) return artifact.status === 'PROPOSED' ? 'NEEDS_APPROVAL' : 'NOT_REVIEWABLE';
  if (decisions.scopeConfirmation === null) return 'NEEDS_SCOPE';
  return decisions.executable ? 'READY' : 'NOT_REVIEWABLE';
}

// The two acts are separate and nothing is offered once the stage forbids it (ADD-11, M04-A08-01, R06-03). An expired
// scope needs a fresh scope act only after a current approval, so it is not offered here; the server also refuses it.
export const mayApprove = (stage: DecisionStage) => stage === 'NEEDS_APPROVAL' || stage === 'APPROVAL_EXPIRED';
export const mayConfirmScope = (stage: DecisionStage) => stage === 'NEEDS_SCOPE';

export type ScopeBindingView = { platform: string; accountId: string; windowStart: string; windowEnd: string };

// The exact scope the owner confirmed, when the decision record carries one (M04-A09-02..04). Absent stays absent.
export function scopeBindingOf(decision: DecisionView | null): ScopeBindingView | null {
  const scope = record((decision as unknown as Record<string, unknown> | null)?.scope);
  return text(scope.platform) && text(scope.accountId) && text(scope.windowStart) && text(scope.windowEnd)
    ? {
        platform: String(scope.platform),
        accountId: String(scope.accountId),
        windowStart: String(scope.windowStart),
        windowEnd: String(scope.windowEnd),
      }
    : null;
}

export type Receipt = {
  eventId: string;
  digest: string;
  evidenceRefs: string[];
  providerReference: string | null;
  occurredAt: string;
};

export type ExecutionClaim =
  | { kind: 'PLAN_ONLY' }
  | { kind: 'NOT_AUTHORISED' }
  | { kind: 'EXECUTOR_UNAVAILABLE'; needed: { operation: string; pack: string } }
  | { kind: 'PENDING'; state: string }
  | { kind: 'FAILED'; reason: string | null }
  | { kind: 'HALTED' }
  | { kind: 'DONE'; receipt: Receipt };

export function eventsFor(
  item: RealWorkArtifactItem,
  calendarItem: ItemView | null,
  timeline: RealWorkTimeline | null
): TimelineEvent[] {
  return (timeline?.events ?? [])
    .filter(
      (event) =>
        event.artifactId === item.artifact.artifactId ||
        (calendarItem !== null && event.workItemId === calendarItem.itemId)
    )
    .sort((left, right) => left.sequence - right.sequence);
}

// What may be said about execution. Only a COMPLETED event bound to this artifact's digest and carrying evidence is a
// receipt; a queued, approved or executing event is pending (ADD-36); plan only and executor-less items claim nothing.
export function executionClaim(
  item: RealWorkArtifactItem,
  facts: PostFacts,
  events: readonly TimelineEvent[]
): ExecutionClaim {
  const bound = events.filter((event) => event.artifactDigest === item.artifact.digest);
  const last = bound[bound.length - 1];
  const done = [...bound].reverse().find((event) => event.state === 'COMPLETED' && event.evidenceRefs.length > 0);
  if (done)
    return {
      kind: 'DONE',
      receipt: {
        eventId: done.eventId,
        digest: done.artifactDigest ?? '',
        evidenceRefs: done.evidenceRefs,
        providerReference: done.providerReference ?? null,
        occurredAt: done.occurredAt,
      },
    };
  if (last?.state === 'FAILED') return { kind: 'FAILED', reason: last.reasonCode ?? null };
  if (last?.state === 'HALTED') return { kind: 'HALTED' };
  if (last) return { kind: 'PENDING', state: last.state === 'COMPLETED' ? 'EXECUTING' : last.state };
  if (facts.executorNeeded) return { kind: 'EXECUTOR_UNAVAILABLE', needed: facts.executorNeeded };
  if (facts.planOnly) return { kind: 'PLAN_ONLY' };
  return item.decisions.executable ? { kind: 'PENDING', state: 'QUEUED' } : { kind: 'NOT_AUTHORISED' };
}
