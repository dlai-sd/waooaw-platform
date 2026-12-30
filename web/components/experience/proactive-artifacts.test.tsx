// covers S11 M05-A01-01..03, M05-A03-01/02, M05-A04-01..04, M05-A05-01, AR-07-01, P04-A01-01..03, J07-01, J07-03, J07-04, R07-01, R07-03, ADD-18, ADD-19, ADD-20
// covers S11 (explicit) M05-A01-02, M05-A03-02, M05-A04-04, P04-A01-02, P04-A01-03, J07-02, R07-02
import { render, screen } from '@testing-library/react';
import type { RealWorkArtifactItem, RealWorkSnapshot, TimelineEvent } from '@/lib/api/real-work-types';
import { experienceCopy } from '@/lib/experience/copy';
import { proactiveFromRealWork } from '@/lib/experience/proactive/artifacts';
import { authorityFromDelegation } from '@/lib/experience/proactive/authority';
import { presentProactive } from '@/lib/experience/proactive/model';
import { ProactiveBriefing } from './proactive/ProactiveBriefing';

const { copy } = experienceCopy('en');

const item = (id: string, over: Record<string, unknown> = {}, decided = false): RealWorkArtifactItem =>
  ({
    artifact: {
      artifactId: id,
      artifactType: 'CALENDAR_POST_DRAFT',
      version: 1,
      digest: 'a'.repeat(64),
      status: 'PROPOSED',
      plainLanguageSummary: 'A Friday post.',
      limitations: [],
      originDispatchId: 'd1',
      ...over,
    },
    decisions: {
      approval: decided ? { kind: 'APPROVAL', evidenceId: 'ap1', decidedAt: '2026-12-02T00:00:00Z' } : null,
      scopeConfirmation: null,
      executable: false,
      blockedReason: null,
    },
  }) as RealWorkArtifactItem;

const event = (artifactId: string, state: TimelineEvent['state'], sequence = 1): TimelineEvent => ({
  eventId: `e${sequence}`,
  workItemId: 'w1',
  workItemType: 'POST',
  state,
  artifactId,
  evidenceRefs: ['tev-1'],
  occurredAt: '2026-12-03T00:00:00Z',
  sequence,
  sentence: 's',
});

const snapshot = (items: RealWorkArtifactItem[], events: TimelineEvent[] = []): RealWorkSnapshot => ({
  artifacts: { commandContext: null, items },
  timeline: { relationshipId: 'r', events, workItems: [], emergencyStopActive: false },
  outcomes: null,
});

const outcomesOf = (delivery: ReturnType<typeof proactiveFromRealWork>) => {
  if (delivery.source !== 'OUTCOMES') throw new Error('expected outcomes');
  return delivery.outcomes;
};

describe('real-work artifacts as proactive outcomes', () => {
  it('maps status, decision and timeline to proposed, authorised, executed, never inventing measured (ADD-18, A05)', () => {
    const stage = (items: RealWorkArtifactItem[], events: TimelineEvent[] = []) =>
      outcomesOf(proactiveFromRealWork(snapshot(items, events)))[0].lifecycle;
    expect(stage([item('a1')])).toBe('PROPOSED');
    expect(stage([item('a1', { status: 'LOCKED' }, true)])).toBe('AUTHORISED');
    expect(stage([item('a1', { status: 'LOCKED' }, true)], [event('a1', 'COMPLETED')])).toBe('EXECUTED');
    expect(stage([item('a1', { status: 'LOCKED' }, true)], [event('a1', 'FAILED')])).toBe('HALTED');
  });

  it('dedupes by originDispatchId keeping the highest version, and drops superseded and non-autonomous artifacts (A03, AR-07, P04-A01)', () => {
    const outcomes = outcomesOf(
      proactiveFromRealWork(
        snapshot([
          item('a1', { version: 1 }),
          item('a2', { version: 2 }),
          item('a3', { originDispatchId: null }),
          item('a4', { originDispatchId: 'd2', status: 'SUPERSEDED' }),
        ])
      )
    );
    expect(outcomes.map((outcome) => outcome.outcomeId)).toEqual(['a2']);
  });

  it('uses only existing fields: summary, digest evidence and subject; ranks decision-pending first (ADD-19)', () => {
    const outcomes = outcomesOf(
      proactiveFromRealWork(
        snapshot([
          item('a1', { originDispatchId: 'd1', status: 'LOCKED' }, true),
          item('a2', { originDispatchId: 'd2' }),
        ])
      )
    );
    expect(outcomes[1].evidenceRefs[0]).toBe(`artifact:a2@${'a'.repeat(12)}`);
    expect(outcomes[1].summary).toBe('A Friday post.');
    expect(outcomes[1].attentionClass).toBeUndefined();
    const { attention } = presentProactive(outcomes, { relationshipStopped: false, authority: 'ACTIVE' });
    expect(attention.map((entry) => entry.subjectRef)).toEqual(['a2', 'a1']);
  });

  it('says the origin is not projected when no artifact carries the field, instead of showing nothing meaningful', () => {
    const bare = item('a1');
    const { originDispatchId: _omitted, ...artifactWithoutOrigin } = bare.artifact as Record<string, unknown>;
    const delivery = proactiveFromRealWork(snapshot([{ ...bare, artifact: artifactWithoutOrigin } as typeof bare]));
    expect(delivery).toEqual({ source: 'UNAVAILABLE', reason: 'ORIGIN_NOT_PROJECTED' });
    render(
      <ProactiveBriefing
        context={{ relationshipStopped: false, authority: 'ACTIVE' }}
        delivery={delivery}
        experienceCopy={copy}
      />
    );
    expect(screen.getByText(/cannot be told apart/)).toBeInTheDocument();
    expect(proactiveFromRealWork(null)).toEqual({ source: 'UNAVAILABLE', reason: 'NO_SNAPSHOT' });
  });

  it('holds pending items when authority is revoked and says nothing pushes to the customer (A04)', () => {
    render(
      <ProactiveBriefing
        context={{ relationshipStopped: false, authority: 'REVOKED' }}
        delivery={proactiveFromRealWork(snapshot([item('a1')]))}
        experienceCopy={copy}
      />
    );
    expect(screen.getByText('Held: no longer allowed to proceed')).toBeInTheDocument();
    expect(screen.getByText(/not notified of these automatically/)).toBeInTheDocument();
  });
});

describe('authorityFromDelegation', () => {
  it('maps the delegated-autonomy answer and never invents a fence', () => {
    expect(authorityFromDelegation(200, { state: 'ACTIVE', revision: 2, allowed: ['PAUSE'] })).toBe('ACTIVE');
    expect(authorityFromDelegation(200, { state: 'PAUSED' })).toBe('PAUSED');
    expect(authorityFromDelegation(200, { state: 'REVOKED' })).toBe('REVOKED');
    expect(authorityFromDelegation(200, { state: 'NOT_GRANTED' })).toBe('UNKNOWN');
    expect(authorityFromDelegation(404, { state: 'ACTIVE' })).toBe('UNKNOWN');
    expect(authorityFromDelegation(503, null)).toBe('UNKNOWN');
    expect(authorityFromDelegation(200, { state: 'SOMETHING' })).toBe('UNKNOWN');
  });
});
