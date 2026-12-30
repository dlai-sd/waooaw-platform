// covers S05 M02-A10-01, M02-A10-02, M02-A11-03, M02-A11-04, M02-A11-05, M04-A01-02, R03-01, R01-I01-01, R01-I02-01-a/b, R01-I03-01, R01-I03-02-a/b, R01-I04-01, R01-I04-02-a/b,
// J05-04, CSA-A09-03, COMP-13, ADD-10; S06 P05-A04-01..03, M02-A09-01-a/b, COMP-14, COMP-15, ADD-36
// covers S05 (explicit) J05-01, R01-I03-02-b; S14 M06-A03-01
import { composerCopy as copy } from './composer-copy';
import {
  appendHistory,
  evaluateAttachment,
  newAttempt,
  noticeFor,
  operationLine,
  readHistory,
  sendIntent,
  stepHistory,
  uploadNotice,
} from './composer-logic';
import type { ContributionResult, InteractionEnvelope } from '@/lib/experience/envelope';

const rel = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';
const ctx = async () => ({ contextVersion: 'v2' });

function script(...results: ContributionResult[]) {
  const seen: InteractionEnvelope[] = [];
  const submit = jest.fn(async (envelope: InteractionEnvelope) => {
    seen.push(envelope);
    return results.shift() ?? ({ kind: 'UNAVAILABLE', retryable: true } as ContributionResult);
  });
  return { submit, seen };
}

describe('sendIntent', () => {
  it('sends with no skill and no model, about the relationship when nothing is pointed at (ADD-10, M02-A10-01/02)', async () => {
    const { submit, seen } = script({ kind: 'ACCEPTED', operationId: 'op', replayed: false });
    const outcome = await sendIntent({
      relationshipId: rel,
      attempt: newAttempt('Plan next week'),
      contextSource: ctx,
      submit,
    });
    expect(outcome).toMatchObject({ kind: 'ACCEPTED', operationId: 'op', contextVersion: 'v2' });
    expect(Object.keys(seen[0])).not.toEqual(expect.arrayContaining(['skillId', 'model']));
    expect(seen[0].subject.subjectId).toBe(rel);
    expect(seen[0].contextKey).toBeUndefined();
  });

  it('binds a pointed subject at its own version (M04-A01-01 client side, COMP-12)', async () => {
    const { submit, seen } = script({ kind: 'ACCEPTED', operationId: 'op', replayed: false });
    await sendIntent({
      relationshipId: rel,
      attempt: newAttempt('Approve this'),
      contextSource: ctx,
      subject: { subjectId: 'campaign-1', subjectVersion: '7', contextKey: 'CAMPAIGN' },
      submit,
    });
    expect(seen[0].subject).toEqual({ subjectId: 'campaign-1', subjectVersion: '7' });
    expect(seen[0].contextKey).toBe('CAMPAIGN');
  });

  it('refreshes a stale context once and resends the same key, never substituting silently (R01-I03-01/02, J05-04)', async () => {
    const { submit, seen } = script({ kind: 'STALE' }, { kind: 'ACCEPTED', operationId: 'op', replayed: false });
    const outcome = await sendIntent({
      relationshipId: rel,
      attempt: newAttempt('x'),
      contextSource: ctx,
      contextVersion: 'v1',
      submit,
    });
    expect(seen.map((envelope) => envelope.contextVersion)).toEqual(['v1', 'v2']);
    expect(seen[0].idempotencyKey).toBe(seen[1].idempotencyKey);
    expect(outcome).toMatchObject({ kind: 'ACCEPTED', contextVersion: 'v2' });
  });

  it('fails visibly, retryable, when the context cannot be refreshed or stays stale', async () => {
    const same = script({ kind: 'STALE' });
    const outcome = await sendIntent({
      relationshipId: rel,
      attempt: newAttempt('x'),
      contextSource: async () => ({ contextVersion: 'v1' }),
      contextVersion: 'v1',
      submit: same.submit,
    });
    expect(outcome).toEqual({ kind: 'FAILED', reason: 'CONTEXT', retryable: true });
    expect(same.submit).toHaveBeenCalledTimes(1);
  });

  it('maps selection-required to one clarification and never a skill menu (R01-I02-01-a/b, R01-I01-01)', async () => {
    const { submit } = script({ kind: 'SKILL_SELECTION_REQUIRED' });
    const outcome = await sendIntent({ relationshipId: rel, attempt: newAttempt('x'), contextSource: ctx, submit });
    const notice = noticeFor(outcome, copy);
    expect(outcome).toEqual({ kind: 'CLARIFY' });
    expect(notice).toEqual({ tone: 'info', text: copy.clarify });
    expect(notice?.text).not.toMatch(/skill|model|capabilit/i);
  });

  it('shows STOPPED as a business sentence and sends nothing further (R01-I05-01-b)', async () => {
    const { submit } = script({ kind: 'STOPPED' });
    const outcome = await sendIntent({ relationshipId: rel, attempt: newAttempt('x'), contextSource: ctx, submit });
    expect(noticeFor(outcome, copy)?.text).toBe(copy.stoppedNotice);
    expect(submit).toHaveBeenCalledTimes(1);
  });

  it('retries an unknown outcome under the same key so a replay cannot duplicate work (CSA-A09-03, COMP-13, R01-I04-01/02)', async () => {
    const attempt = newAttempt('x');
    const first = script({ kind: 'UNAVAILABLE', retryable: true });
    const failure = await sendIntent({
      relationshipId: rel,
      attempt,
      contextSource: ctx,
      contextVersion: 'v2',
      submit: first.submit,
    });
    expect(noticeFor(failure, copy)).toMatchObject({ tone: 'error', retry: true });
    const second = script({ kind: 'ACCEPTED', operationId: 'op', replayed: true });
    await sendIntent({ relationshipId: rel, attempt, contextSource: ctx, contextVersion: 'v2', submit: second.submit });
    expect(second.seen[0].idempotencyKey).toBe(first.seen[0].idempotencyKey);
  });

  it('a failed contribution keeps its subject and locale and is retried under the same key; a replay is one contribution (M02-A11-03, M02-A11-04, M02-A11-05)', async () => {
    const attempt = newAttempt('Our hours changed');
    const subject = { subjectId: 'tile-3', subjectVersion: '4', contextKey: 'INDUCTION' };
    const first = script({ kind: 'UNAVAILABLE', retryable: true });
    const failure = await sendIntent({
      relationshipId: rel,
      attempt,
      contextSource: ctx,
      subject,
      locale: 'hi',
      submit: first.submit,
    });
    expect(failure).toMatchObject({ kind: 'FAILED', retryable: true });
    expect(attempt.text).toBe('Our hours changed');
    const second = script({ kind: 'ACCEPTED', operationId: 'op', replayed: true });
    const retried = await sendIntent({
      relationshipId: rel,
      attempt,
      contextSource: ctx,
      subject,
      locale: 'hi',
      submit: second.submit,
    });
    expect(retried).toMatchObject({ kind: 'ACCEPTED', replayed: true });
    expect(second.seen[0]).toMatchObject({
      idempotencyKey: first.seen[0].idempotencyKey,
      subject: { subjectId: 'tile-3', subjectVersion: '4' },
      locale: 'hi',
      text: 'Our hours changed',
    });
    expect(first.seen[0].locale).toBe('hi');
  });

  it('does not send when no context can be read, and keeps the failure retryable', async () => {
    const { submit } = script();
    const outcome = await sendIntent({
      relationshipId: rel,
      attempt: newAttempt('x'),
      contextSource: async () => null,
      submit,
    });
    expect(outcome).toEqual({ kind: 'FAILED', reason: 'CONTEXT', retryable: true });
    expect(submit).not.toHaveBeenCalled();
  });
});

describe('operationLine (ADD-36)', () => {
  it('never words acceptance, queueing or running as complete', () => {
    for (const state of [undefined, 'NOT_STARTED', 'QUEUED', 'RUNNING'] as const)
      expect(operationLine(state, copy)).toMatch(/not (complete|started)|nothing is complete|Waiting/i);
    expect(operationLine('QUEUED', copy)).not.toMatch(/finished/i);
    expect(operationLine('COMPLETED', copy)).toBe(copy.completed);
  });
});

describe('attachments (P05-A04, M02-A09-01)', () => {
  it('admits nothing when the server admits no type and explains the limitation', () => {
    expect(evaluateAttachment({ type: 'application/pdf' }, [])).toEqual({ ok: false, reason: 'NONE_ADMITTED' });
    expect(copy.attachNone).toMatch(/cannot be added/);
  });
  it('rejects an unadmitted type and accepts an admitted one', () => {
    expect(evaluateAttachment({ type: 'image/png' }, ['application/pdf'])).toEqual({
      ok: false,
      reason: 'UNSUPPORTED',
    });
    expect(evaluateAttachment({ type: 'application/pdf' }, ['application/pdf'])).toEqual({ ok: true });
  });
  it('reports a failed quarantine as not added, never as success', () => {
    expect(uploadNotice('QUARANTINE_FAILED', copy)).toMatchObject({ tone: 'error', text: copy.attachQuarantineFailed });
    expect(uploadNotice('FAILED', copy).tone).toBe('error');
  });
});

describe('history (COMP-15)', () => {
  it('keeps a bounded, de-duplicated list and steps through it', () => {
    const store = new Map<string, string>();
    const storage = {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => void store.set(key, value),
    };
    for (let index = 0; index < 25; index += 1) appendHistory(storage, rel, `m${index}`);
    appendHistory(storage, rel, 'm24');
    const history = readHistory(storage, rel);
    expect(history).toHaveLength(20);
    expect(history.at(-1)).toBe('m24');
    expect(stepHistory(history, 0, 'previous')).toEqual({ cursor: 1, text: 'm24' });
    expect(stepHistory(history, 1, 'next')).toEqual({ cursor: 0, text: '' });
    expect(stepHistory([], 0, 'previous')).toEqual({ cursor: 0, text: '' });
  });
});
