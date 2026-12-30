// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S11 (M05-A01, A03, A05, ADD-18, ADD-20); architecture ae02 real-work projections
// Constitutional basis: C-001, C-023, C-059

import type { RealWorkArtifactItem, RealWorkSnapshot, TimelineEvent } from '@/lib/api/real-work-types';
import { humanize } from '@/lib/api/real-work-types';
import type { LifecycleState, ProactiveDelivery, ProactiveOutcomeInput } from '@/lib/experience/proactive/model';
import type { OwnerAlertRef } from '@/lib/experience/proactive/notices';

// The artifact projection the web receives today has no `originDispatchId` (the Business Platform keeps it server-side:
// RealWorkArtifactService.OriginOf). This reads it when a projection supplies it and otherwise says the origin is not
// projected, rather than guessing which artifacts came from standing work.
type OriginItem = RealWorkArtifactItem & {
  artifact: RealWorkArtifactItem['artifact'] & { originDispatchId?: string | null; proposedAt?: string | null };
};

const lastEvent = (events: TimelineEvent[]) => [...events].sort((a, b) => a.sequence - b.sequence).at(-1);

// Only existing fields decide the stage: artifact status and decision state, the artifact's own work-item state in the
// timeline, and an independent outcome claim naming that work item. Nothing is inferred beyond that.
function stageOf(
  item: OriginItem,
  snapshot: RealWorkSnapshot
): { lifecycle: LifecycleState; at: string | null; evidence: string[] } {
  const events = (snapshot.timeline?.events ?? []).filter((event) => event.artifactId === item.artifact.artifactId);
  const latest = lastEvent(events);
  const evidence = events.flatMap((event) => event.evidenceRefs);
  const workItems = new Set(events.map((event) => event.workItemId));
  const measured = (snapshot.outcomes?.outcomes ?? []).some(
    (claim) => claim.derivation === 'INDEPENDENT' && claim.workItemIds.some((id) => workItems.has(id))
  );
  if (latest?.state === 'COMPLETED')
    return { lifecycle: measured ? 'MEASURED' : 'EXECUTED', at: latest.occurredAt, evidence };
  if (latest?.state === 'FAILED' || latest?.state === 'HALTED')
    return { lifecycle: 'HALTED', at: latest.occurredAt, evidence };
  const approved =
    item.artifact.status === 'LOCKED' ||
    item.decisions.approval !== null ||
    latest?.state === 'APPROVED' ||
    latest?.state === 'EXECUTING';
  return {
    lifecycle: approved ? 'AUTHORISED' : 'PROPOSED',
    at: latest?.occurredAt ?? item.artifact.lockedAt ?? item.artifact.proposedAt ?? null,
    evidence,
  };
}

// One entry per originDispatchId (the highest artifact version wins), never a second entry for the same standing event.
export function proactiveFromRealWork(
  snapshot: RealWorkSnapshot | null,
  alerts: OwnerAlertRef[] | null = null
): ProactiveDelivery {
  const items = (snapshot?.artifacts?.items ?? []) as OriginItem[];
  if (!snapshot?.artifacts) return { source: 'UNAVAILABLE', reason: 'NO_SNAPSHOT' };
  if (items.length > 0 && !items.some((item) => 'originDispatchId' in item.artifact))
    return { source: 'UNAVAILABLE', reason: 'ORIGIN_NOT_PROJECTED' };
  // An alert names the artifact version that was proposed first; a later version of the same dispatch shares its origin.
  const originOfArtifact = new Map(
    items.flatMap((item) =>
      item.artifact.originDispatchId
        ? [[item.artifact.artifactId.toLowerCase(), item.artifact.originDispatchId] as const]
        : []
    )
  );
  const alertByOrigin = new Map<string, OwnerAlertRef>();
  for (const alert of alerts ?? []) {
    const origin = originOfArtifact.get(alert.subjectId);
    const seen = origin ? alertByOrigin.get(origin) : undefined;
    if (origin && (!seen || alert.occurredAt > seen.occurredAt)) alertByOrigin.set(origin, alert);
  }
  const byOrigin = new Map<string, OriginItem>();
  for (const item of items) {
    const origin = item.artifact.originDispatchId;
    if (!origin || item.artifact.status === 'SUPERSEDED') continue;
    const seen = byOrigin.get(origin);
    if (!seen || item.artifact.version > seen.artifact.version) byOrigin.set(origin, item);
  }
  const outcomes = [...byOrigin.entries()].map(([origin, item]): ProactiveOutcomeInput => {
    const stage = stageOf(item, snapshot);
    const { artifact } = item;
    return {
      outcomeId: artifact.artifactId,
      dedupeKey: origin,
      revision: artifact.version,
      conclusion: 'MATERIAL',
      lifecycle: stage.lifecycle,
      decisionPending: stage.lifecycle === 'PROPOSED' && item.decisions.approval === null,
      title: humanize(artifact.artifactType),
      summary: artifact.plainLanguageSummary,
      // The artifact's own digest is the evidence that this exact version exists; timeline evidence and approval evidence are added when present.
      evidenceRefs: [
        `artifact:${artifact.artifactId}@${artifact.digest.slice(0, 12)}`,
        ...stage.evidence,
        ...(artifact.approvalEvidenceId ? [artifact.approvalEvidenceId] : []),
      ],
      occurredAt: stage.at ?? '',
      subjectRef: artifact.artifactId,
      ...(alerts === null
        ? {}
        : {
            notice: (() => {
              const alert = alertByOrigin.get(origin);
              return alert
                ? { state: 'ALERTED' as const, readState: alert.readState, occurredAt: alert.occurredAt }
                : { state: 'NOT_ALERTED' as const };
            })(),
          }),
    };
  });
  return { source: 'OUTCOMES', outcomes, alertsChecked: alerts !== null };
}
