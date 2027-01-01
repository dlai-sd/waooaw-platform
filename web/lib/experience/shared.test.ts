/** @jest-environment node */

// covers WC-232 S01 ADD-35, S13 M05-A12-01, CSA-A01-01, CSA-A01-03, S02 D13-01, D13-02, CSA-A08-02, P03-A03-01, P03-A03-03,
// ADD-32, M03-A13-03-a, M03-A13-03-b, CSA-A10 (thresholds), WC232-R005 (no skill)
import {
  buildContributionBody,
  classifyContributionProblem,
  submitContribution,
  type InteractionEnvelope,
} from './envelope';
import { availabilityCopyKey, countsAsDelivered, resolveAvailability, AVAILABILITY_STATES } from './availability';
import { RIGHTS, rightsFor } from './rights';
import { EXPERIENCE_THRESHOLDS, meetsThresholds } from './thresholds';
import { publicIdentity, renderPlan } from './declarations';

const key = '5f33925b-fb0c-4366-8414-7f85309639b9';
const envelope: InteractionEnvelope = {
  relationshipId: '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11',
  subject: { subjectId: 'subject-1', subjectVersion: 'v7' },
  contextVersion: 'ctx-3',
  idempotencyKey: key,
  locale: 'hi',
  contributionKind: 'TEXT',
  contextKey: 'review',
  text: 'Approve the plan',
};
const digest = async () => 'a'.repeat(64);
const reply = (status: number, body: unknown) =>
  jest.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }));

describe('interaction envelope', () => {
  it('sends the Idempotency-Key header and never a skill', async () => {
    const fetcher = reply(202, { operationId: 'op-1' });
    const result = await submitContribution({ ...envelope, ...({ skillId: 'x' } as object) }, { fetcher, digest });
    expect(result).toEqual({ kind: 'ACCEPTED', operationId: 'op-1', replayed: false });
    const [url, init] = fetcher.mock.calls[0];
    expect(url).toBe(`/api/conversations/${envelope.relationshipId}/contributions`);
    expect(init.headers['Idempotency-Key']).toBe(key);
    expect(init.body).not.toMatch(/skill/i);
    expect(init.headers['X-Customer-Locale']).toBe('hi-IN');
  });

  it('sends no locale header for an unsupported locale (M07-A08-01)', async () => {
    const fetcher = reply(202, { operationId: 'op-1' });
    await submitContribution({ ...envelope, locale: 'xx' }, { fetcher, digest });
    expect(fetcher.mock.calls[0][1].headers['X-Customer-Locale']).toBeUndefined();
  });

  it('maps subject to the context hint and expected source version, and the digest to 64 hex', async () => {
    const body = await buildContributionBody(envelope, digest);
    expect(body).toMatchObject({
      contributionKind: 'TEXT',
      text: 'Approve the plan',
      contextHint: { contextKey: 'review', subjectReference: 'subject-1' },
      expectedSourceVersion: 'v7',
      payloadDigest: 'a'.repeat(64),
    });
    expect(Object.keys(body)).not.toContain('skillId');
  });

  it('carries reviewed voice by reference, without text', async () => {
    const voice = {
      ...envelope,
      contributionKind: 'REVIEWED_VOICE' as const,
      text: undefined,
      acceptedVoiceContributionReference: key,
    };
    const body = await buildContributionBody(voice, digest);
    expect(body).toMatchObject({ acceptedVoiceContributionReference: key });
    expect(body).not.toHaveProperty('text');
  });

  it.each([
    [423, 'stop_active', 'STOPPED'],
    [423, 'CONVERSATION_STOPPED', 'STOPPED'],
    [409, 'context_stale', 'STALE'],
    [409, 'CONVERSATION_CONTEXT_STALE', 'STALE'],
    [409, 'CONVERSATION_SKILL_SELECTION_REQUIRED', 'SKILL_SELECTION_REQUIRED'],
    [409, 'context_ambiguous', 'SKILL_SELECTION_REQUIRED'],
    [409, 'idempotency_conflict', 'IDEMPOTENCY_CONFLICT'],
    [404, 'not_accessible', 'NOT_ACCESSIBLE'],
    [401, 'x', 'SIGNED_OUT'],
    [400, 'invalid_request', 'INVALID'],
  ])('maps %i %s to %s', (status, code, kind) => {
    expect(classifyContributionProblem(status, code).kind).toBe(kind);
  });

  it('does not invent a skill when selection is required, and reports a transport failure as retryable', async () => {
    const fetcher = reply(409, { code: 'CONVERSATION_SKILL_SELECTION_REQUIRED' });
    expect(await submitContribution(envelope, { fetcher, digest })).toEqual({ kind: 'SKILL_SELECTION_REQUIRED' });
    expect(fetcher).toHaveBeenCalledTimes(1);
    const down = jest.fn().mockRejectedValue(new Error('offline'));
    expect(await submitContribution(envelope, { fetcher: down, digest })).toEqual({
      kind: 'UNAVAILABLE',
      retryable: true,
    });
  });

  it('refuses a non-UUID Idempotency-Key without calling the network', async () => {
    const fetcher = jest.fn();
    expect(await submitContribution({ ...envelope, idempotencyKey: 'nope' }, { fetcher, digest })).toEqual({
      kind: 'INVALID',
    });
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('does not count an accepted-without-operation answer as delivered', async () => {
    expect(await submitContribution(envelope, { fetcher: reply(202, {}), digest })).toEqual({
      kind: 'UNAVAILABLE',
      retryable: false,
    });
  });
});

describe('availability', () => {
  it('counts only AVAILABLE as delivered', () => {
    expect(AVAILABILITY_STATES.filter(countsAsDelivered)).toEqual(['AVAILABLE']);
    for (const state of AVAILABILITY_STATES) expect(availabilityCopyKey(state)).toMatch(/^availability/);
  });
  it('resolves unknown, flag-off, no-route, stopped and stale truthfully', () => {
    expect(resolveAvailability({})).toBe('UNKNOWN_INTERIM');
    expect(resolveAvailability({ flagOn: false })).toBe('UNAVAILABLE_FLAG_OFF');
    expect(resolveAvailability({ hasRoute: false, flagOn: false })).toBe('UNAVAILABLE_NO_ROUTE');
    expect(resolveAvailability({ stale: true })).toBe('STALE');
    expect(resolveAvailability({ forbidden: true, reported: 'AVAILABLE' })).toBe('FORBIDDEN');
    expect(resolveAvailability({ relationshipStopped: true, forbidden: true })).toBe('STOPPED');
  });
});

describe('direct rights registry', () => {
  it('lists every right with an existing route and no model need', () => {
    expect(RIGHTS.map((right) => right.id)).toEqual([
      'STOP',
      'DELEGATED_AUTONOMY',
      'BILLING',
      'DATA_REQUESTS',
      'EVIDENCE_EXPORT',
      'LEARNING',
    ]);
    expect(RIGHTS.every((right) => right.needsModel === false)).toBe(true);
    expect(rightsFor(envelope.relationshipId).find((right) => right.id === 'STOP')?.route).toBe('/api/emergency-stop');
  });
  it('keeps every right when stopped; the flagged learning right is unknown, never claimed available', () => {
    const rights = rightsFor(envelope.relationshipId, { stopped: true });
    expect(rights).toHaveLength(6);
    expect(rights.find((right) => right.id === 'STOP')?.availability).toBe('STOPPED');
    expect(rights.find((right) => right.id === 'LEARNING')?.availability).toBe('UNKNOWN_INTERIM');
  });
});

describe('thresholds', () => {
  it('holds the Founder-accepted numbers', () => {
    expect(EXPERIENCE_THRESHOLDS).toMatchObject({
      maxTapsToProfessional: 2,
      reviewMedianSeconds: 30,
      reviewP90Seconds: 60,
    });
  });
  it('passes only measured samples within the thresholds', () => {
    expect(meetsThresholds([]).ok).toBe(false);
    expect(meetsThresholds([{ taps: 2, reviewSeconds: 20, reasked: 0 }]).ok).toBe(true);
    expect(meetsThresholds([{ taps: 3, reviewSeconds: 20, reasked: 0 }]).failures).toContain(
      'taps to the professional'
    );
    expect(meetsThresholds([{ taps: 1, reviewSeconds: 70, reasked: 1 }]).failures).toEqual(
      expect.arrayContaining(['review median', 'review p90', 're-asking across channels'])
    );
  });
});

describe('declaration plan', () => {
  const base = { outputId: 'o1', componentId: 'c1', data: {} };
  it('maps a known neutral kind and an existing native kind', () => {
    expect(
      renderPlan({ ...base, componentKind: 'LIST', kindVersion: 1, data: { items: [{ label: 'A', value: '1' }] } })
        .blocks[0]
    ).toMatchObject({ type: 'list' });
    expect(renderPlan({ ...base, componentKind: 'PUZZLE', kindVersion: 1 }).blocks[0]).toMatchObject({
      type: 'native',
    });
  });
  it('turns an unknown kind or version into a truthful unavailable block with its fallback text', () => {
    const plan = renderPlan({
      ...base,
      componentKind: 'HOLOGRAM',
      kindVersion: 9,
      fallback: [{ type: 'TEXT', data: { text: 'Plain words' } }],
    });
    expect(plan.blocks).toEqual([
      { type: 'unavailable', componentKind: 'HOLOGRAM', kindVersion: 9, fallbackText: ['Plain words'] },
    ]);
    expect(renderPlan({ ...base, componentKind: 'PUZZLE', kindVersion: 2 }).blocks[0].type).toBe('unavailable');
  });
  it('shows the disclosed name and never derives or rewrites an internal designation', () => {
    expect(publicIdentity({ displayName: 'DiMaP — Digital Marketing Professional', professionalType: 'DMA' })).toBe(
      'DiMaP — Digital Marketing Professional'
    );
    expect(publicIdentity({ displayName: '', professionalType: 'DMA' })).toBe('DMA');
    expect(publicIdentity(null)).toBe('');
  });
});

describe('WC235-R001 not-ready refusal', () => {
  it('keeps the next step the server named for a 409 state conflict', () => {
    expect(classifyContributionProblem(409, 'source_version_conflict', 'Confirm a goal first.')).toEqual({
      kind: 'NOT_READY',
      title: 'Confirm a goal first.',
    });
  });

  it('never treats a 409 without a title as ready', () => {
    expect(classifyContributionProblem(409, 'source_version_conflict').kind).toBe('UNAVAILABLE');
  });
});
