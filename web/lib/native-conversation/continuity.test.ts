// covers WC-232 S04 (induction continuity, API05): parse, empty-not-error, switch off, unreadable, no mutation
import { carriedOf, loadContinuity, noContinuity, parseContinuity, pieceOf } from './continuity';

const trialId = '33333333-3333-4333-8333-333333333333';
const trialRelationshipId = '44444444-4444-4444-8444-444444444444';
const answer = {
  schemaVersion: '1.0',
  relationshipId: '55555555-5555-4555-8555-555555555555',
  switchOn: true,
  trialHire: true,
  link: { kind: 'TRIAL_CONVERSION', linkedAt: '2026-12-18T09:30:00Z', sourceTrialId: trialId, trialRelationshipId },
  carried: [
    { kind: 'FACT', ref: 'city:OWNER_STATED:ev-1', sourceTrialId: trialId },
    { kind: 'LESSON', ref: 'lesson-1', sourceTrialId: trialId },
    { kind: 'UNKNOWN', ref: 'x', sourceTrialId: trialId },
  ],
  pieces: [
    {
      kind: 'PROFILE',
      state: 'REFERENCED_FROM_TRIAL',
      outputId: 'o-1',
      declaredAt: '2026-12-10T00:00:00Z',
      sourceTrialId: trialId,
      sourceRelationshipId: trialRelationshipId,
    },
  ],
};

describe('trial-hire continuity parser', () => {
  it('keeps the link, the carried references and the referenced pieces with their provenance', () => {
    const view = parseContinuity(answer);
    expect(view.available).toBe(true);
    expect(view.trialHire).toBe(true);
    expect(view.link?.sourceTrialId).toBe(trialId);
    expect(carriedOf(view, 'FACT')).toHaveLength(1);
    expect(carriedOf(view, 'LESSON')[0].ref).toBe('lesson-1');
    expect(view.carried).toHaveLength(2);
    expect(pieceOf(view, 'PROFILE')?.sourceRelationshipId).toBe(trialRelationshipId);
    expect(pieceOf(view, 'PUZZLE')).toBeNull();
  });

  it('a hire with no trial is available and empty, not an error', () => {
    const view = parseContinuity({ switchOn: true, trialHire: false, link: null, carried: [], pieces: [] });
    expect(view).toEqual({ available: true, trialHire: false, link: null, carried: [], pieces: [] });
  });

  it('switch off or a malformed answer shows nothing and never claims continuity', () => {
    expect(parseContinuity({ switchOn: false })).toEqual(noContinuity);
    expect(parseContinuity(null)).toEqual(noContinuity);
    expect(parseContinuity({ switchOn: true, trialHire: true, link: { kind: 'OTHER' } }).trialHire).toBe(false);
  });

  it('reads with GET only and turns a failed read into no continuity', async () => {
    const ok = jest.fn().mockResolvedValue({ ok: true, json: async () => answer });
    expect((await loadContinuity('rel/1', ok as unknown as typeof fetch)).trialHire).toBe(true);
    expect(ok.mock.calls[0][0]).toBe('/api/relationships/rel%2F1/trial-hire-continuity');
    expect(ok.mock.calls[0][1].method).toBeUndefined();
    const failing = jest.fn().mockRejectedValue(new Error('down'));
    expect(await loadContinuity('r', failing as unknown as typeof fetch)).toEqual(noContinuity);
    const notFound = jest.fn().mockResolvedValue({ ok: false });
    expect(await loadContinuity('r', notFound as unknown as typeof fetch)).toEqual(noContinuity);
  });
});
