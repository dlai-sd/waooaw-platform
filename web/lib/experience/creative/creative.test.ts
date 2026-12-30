/** @jest-environment node */

// covers S09 M04-A02-01, M04-A02-02, M04-A03-01, M04-A04-03, M04-A13-01..04, P03-A02-01..03, BP04-01..09, BP04-11, ADD-13, ADD-14;
// S10 M04-A06-03, M04-A07-01..03, M04-A08-01, M04-A14-01..02, AR-06-01, R06-02, R06-03, ADD-11, ADD-36, P03-A02-04, J06-02, J06-03
import type { ItemView } from '@/lib/agent-operation';
import type { RealWorkArtifactItem, TimelineEvent } from '@/lib/api/real-work-types';
import { feedbackEnvelope, requestRevision } from './feedback';
import {
  artifactFor,
  compareVersions,
  decisionStage,
  directionOf,
  eventsFor,
  executionClaim,
  groupForView,
  mayApprove,
  mayConfirmScope,
  mediaStates,
  placementOf,
  postFacts,
  scopeBindingOf,
  staleApprovalOf,
  versionChain,
} from './model';

const digestA = 'a'.repeat(64);
const digestB = 'b'.repeat(64);
const decision = { kind: 'APPROVAL' as const, evidenceId: 'e1', decidedAt: '2026-01-01T00:00:00Z' };
const art = (
  over: Partial<RealWorkArtifactItem['artifact']> = {},
  dec: Partial<RealWorkArtifactItem['decisions']> = {}
): RealWorkArtifactItem => ({
  artifact: {
    artifactId: 'art-1',
    artifactType: 'CALENDAR_POST_DRAFT',
    version: 1,
    digest: digestA,
    status: 'PROPOSED',
    plainLanguageSummary: 'A post',
    limitations: [],
    ...over,
  },
  decisions: { approval: null, scopeConfirmation: null, executable: false, blockedReason: null, ...dec },
});
const item = (over: Partial<ItemView> = {}): ItemView =>
  ({
    itemId: 'i1',
    kind: 'CONTENT',
    title: 'Post',
    state: 'PROPOSED',
    payload: {},
    startDate: '2026-02-03',
    ...over,
  }) as ItemView;
const event = (over: Partial<TimelineEvent>): TimelineEvent => ({
  eventId: 'ev1',
  workItemId: 'w1',
  workItemType: 'POST',
  state: 'APPROVED',
  artifactId: 'art-1',
  artifactDigest: digestA,
  evidenceRefs: [],
  occurredAt: '2026-02-03T10:00:00Z',
  sequence: 1,
  sentence: '',
  ...over,
});

describe('calendar truth', () => {
  it('a dated suggestion is a tentative hint, never a slot (M04-A03-01)', () => {
    expect(placementOf(item())).toBe('TENTATIVE_HINT');
    expect(placementOf(item({ state: 'SCHEDULED' }))).toBe('SLOT');
    expect(placementOf(item({ startDate: null }))).toBe('UNDATED');
  });

  it('month, week, platform and storyboard are projections of the same entries (BP04-06..09)', () => {
    const entries = [
      item({ itemId: 'a', platformId: 'facebook' }),
      item({ itemId: 'b', kind: 'EVENT', startDate: '2026-03-01' }),
    ];
    expect(groupForView(entries, 'MONTH', '2026-02-01').flatMap((g) => g.items)).toHaveLength(2);
    expect(groupForView(entries, 'WEEK', '2026-02-01').flatMap((g) => g.items.map((i) => i.itemId))).toEqual(['a']);
    expect(groupForView(entries, 'PLATFORMS', '2026-02-01').map((g) => g.key)).toContain('facebook');
    expect(groupForView(entries, 'STORYBOARD', '2026-02-01')[0].items.map((i) => i.itemId)).toEqual(['a']);
  });

  it('shows only the direction the brief holds (BP04-01..05)', () => {
    const direction = directionOf(item({ kind: 'CAMPAIGN_BRIEF', payload: { theme: 'Spring', palette: ['#fff'] } }));
    expect(direction).toMatchObject({ theme: 'Spring', palette: ['#fff'], tone: null, objective: null });
  });
});

describe('media and artifact facts', () => {
  it('never fabricates a preview: a reference is unavailable and no brief-only media is called actual (M04-A04-03, P03-A02-03, ADD-13)', () => {
    const withMedia = mediaStates(postFacts({ media: [{ assetRef: 'asset-9', aiGenerated: true }] }));
    expect(withMedia).toEqual([{ kind: 'PREVIEW_UNAVAILABLE', assetRef: 'asset-9', aiGenerated: true }]);
    expect(mediaStates(postFacts({ imageBrief: 'A sunset' }))).toEqual([{ kind: 'BRIEF_ONLY', brief: 'A sunset' }]);
  });

  it('reads review checks and limitations and defaults an unknown publish path to plan only (ADD-14, P03-A02-02)', () => {
    const facts = postFacts({
      reviewChecks: [{ checkId: 'tone', passed: false, detail: 'x' }],
      limitations: ['no executor'],
    });
    expect(facts.reviewChecks[0]).toMatchObject({ checkId: 'tone', passed: false });
    expect(facts.limitations).toEqual(['no executor']);
    expect(facts.planOnly).toBe(true);
  });

  it('links an artifact only through a reference the record carries', () => {
    expect(artifactFor(item({ sourceRef: 'art-1' }), [art()])).not.toBeNull();
    expect(artifactFor(item(), [art()])).toBeNull();
  });

  it('shares the work id and the current version: a replaced version leads to its replacement, a pending successor does not (M04-A02-01, M04-A02-02, M04-A06-03)', () => {
    const replaced = art({ status: 'SUPERSEDED' });
    const successor = art({ artifactId: 'art-2', version: 2, digest: digestB, supersedesArtifactId: 'art-1' });
    expect(artifactFor(item({ sourceRef: 'art-1' }), [replaced, successor])?.artifact.artifactId).toBe('art-2');
    const pending = art({ artifactId: 'art-2', version: 2, digest: digestB, supersedesArtifactId: 'art-1' });
    expect(artifactFor(item({ sourceRef: 'art-1' }), [art({ status: 'LOCKED' }), pending])?.artifact.artifactId).toBe(
      'art-1'
    );
  });
});

describe('versions and stale approval', () => {
  const v1 = art({}, { approval: decision });
  const v2 = art({
    artifactId: 'art-2',
    version: 2,
    digest: digestB,
    supersedesArtifactId: 'art-1',
    plainLanguageSummary: 'Changed',
  });
  it('keeps the prior version and marks its approval as not applying to the new one (M04-A07, R06-02, AR-06-01)', () => {
    expect(versionChain(v2, [v1, v2]).map((e) => e.artifact.version)).toEqual([2, 1]);
    expect(staleApprovalOf(v1, v2)).toBe(true);
    expect(compareVersions(v1, v2).map((d) => d.field)).toContain('summary');
  });
});

describe('decisions', () => {
  it('offers the acts in order and never scope before approval (M04-A08-01, R06-03, J06-03)', () => {
    const proposed = art();
    expect(decisionStage(proposed)).toBe('NEEDS_APPROVAL');
    expect(mayApprove('NEEDS_APPROVAL') && !mayConfirmScope('NEEDS_APPROVAL')).toBe(true);
    const approved = art({}, { approval: decision });
    expect(decisionStage(approved)).toBe('NEEDS_SCOPE');
    expect(mayConfirmScope('NEEDS_SCOPE')).toBe(true);
  });

  it('refuses expired approval and scope from the server reason (ADD-11)', () => {
    expect(decisionStage(art({}, { approval: decision, blockedReason: 'APPROVAL_EXPIRED' }))).toBe('APPROVAL_EXPIRED');
    const expiredScope = decisionStage(
      art({}, { approval: decision, scopeConfirmation: decision, blockedReason: 'SCOPE_CONFIRMATION_EXPIRED' })
    );
    expect(expiredScope).toBe('SCOPE_EXPIRED');
    expect(mayApprove(expiredScope) || mayConfirmScope(expiredScope)).toBe(false);
  });

  it('shows a superseded version as replaced with no act (M04-A07)', () => {
    const stage = decisionStage(art({ status: 'SUPERSEDED' }, { approval: decision }));
    expect(stage).toBe('SUPERSEDED');
    expect(mayApprove(stage) || mayConfirmScope(stage)).toBe(false);
  });

  it('shows the exact scope binding only when recorded (M04-A09, ADD-12)', () => {
    const scope = { platform: 'facebook', accountId: 'acct', windowStart: '2026-02-03', windowEnd: '2026-02-04' };
    expect(scopeBindingOf({ ...decision, scope } as never)).toEqual(scope);
    expect(scopeBindingOf(decision)).toBeNull();
  });
});

describe('execution claims', () => {
  const ready = art({ status: 'LOCKED' }, { approval: decision, scopeConfirmation: decision, executable: true });
  it('makes no claim for plan only or an unavailable executor (P03-A02-02, P03-A02-04, M04-A05-01)', () => {
    expect(executionClaim(ready, postFacts({ planOnly: true }), []).kind).toBe('PLAN_ONLY');
    expect(
      executionClaim(ready, postFacts({ planOnly: false, executorNeeded: { operation: 'post', pack: 'p' } }), []).kind
    ).toBe('EXECUTOR_UNAVAILABLE');
  });

  it('queued or executing work is pending, never completed (ADD-36)', () => {
    const claim = executionClaim(ready, postFacts({ planOnly: false }), [event({ state: 'EXECUTING' })]);
    expect(claim).toEqual({ kind: 'PENDING', state: 'EXECUTING' });
  });

  it('a receipt needs a completed event for this digest with evidence (M04-A14-01, P03-A01-01)', () => {
    const facts = postFacts({ planOnly: false });
    expect(executionClaim(ready, facts, [event({ state: 'COMPLETED' })]).kind).toBe('PENDING');
    expect(
      executionClaim(ready, facts, [event({ state: 'COMPLETED', artifactDigest: digestB, evidenceRefs: ['x'] })]).kind
    ).not.toBe('DONE');
    expect(executionClaim(ready, facts, [event({ state: 'COMPLETED', evidenceRefs: ['x'] })]).kind).toBe('DONE');
    expect(executionClaim(ready, facts, [event({ state: 'FAILED', reasonCode: 'E' })]).kind).toBe('FAILED');
  });

  it('matches timeline events by artifact or calendar work id', () => {
    expect(
      eventsFor(ready, item({ itemId: 'w1' }), {
        relationshipId: 'r',
        events: [event({ artifactId: 'other' })],
        workItems: [],
        emergencyStopActive: false,
      })
    ).toHaveLength(1);
  });
});

describe('versioned feedback', () => {
  const current = art({ version: 3 });
  it('binds the request to the artifact id, version and digest and never uses a decision command (J06-01, J06-02)', () => {
    const envelope = feedbackEnvelope({
      relationshipId: 'r',
      item: current,
      contextVersion: 'w1',
      feedback: ' shorter ',
      idempotencyKey: '5f33925b-fb0c-4366-8414-7f85309639b9',
    });
    expect(envelope.subject).toEqual({ subjectId: 'art-1', subjectVersion: '3' });
    expect(envelope.text).toContain('version 3');
    expect(envelope.text).toContain(digestA.slice(0, 12));
    expect(envelope.contributionKind).toBe('TEXT');
  });

  it('refuses empty, over-long and superseded feedback without sending', async () => {
    const fetcher = jest.fn();
    const base = { relationshipId: 'r', contextVersion: 'w1' };
    expect((await requestRevision({ ...base, item: current, feedback: '  ' }, { fetcher })).kind).toBe('EMPTY');
    expect((await requestRevision({ ...base, item: current, feedback: 'x'.repeat(2001) }, { fetcher })).kind).toBe(
      'TOO_LONG'
    );
    expect(
      (await requestRevision({ ...base, item: art({ status: 'SUPERSEDED' }), feedback: 'ok' }, { fetcher })).kind
    ).toBe('SUPERSEDED');
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('sends one idempotent contribution for a current version', async () => {
    const fetcher = jest.fn().mockResolvedValue(new Response(JSON.stringify({ operationId: 'op1' }), { status: 202 }));
    const outcome = await requestRevision(
      {
        relationshipId: '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11',
        contextVersion: 'w1',
        item: current,
        feedback: 'shorter',
      },
      { fetcher, digest: async () => digestA }
    );
    expect(outcome).toEqual({ kind: 'SENT', result: { kind: 'ACCEPTED', operationId: 'op1', replayed: false } });
    expect(fetcher.mock.calls[0][1].headers['Idempotency-Key']).toMatch(/^[0-9a-f-]{36}$/);
  });
});
