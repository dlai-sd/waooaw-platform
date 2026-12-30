// covers WC-232 S08 (package suitability): unhired pick, early-hire consistent / differs with server reasons, unavailable is not a pass
import { loadPackageFit, noPackageFit, parsePackageFit, pickedFit, reasonsToShow } from './package-fit';

const recommendation = {
  recommendedCode: 'GROWTH',
  fits: [
    {
      packageCode: 'STARTER',
      name: 'Starter',
      fitWord: 'Tight',
      fitText: 'A tight fit',
      coverageText: 'Covers the basics',
      isPick: false,
    },
    {
      packageCode: 'GROWTH',
      name: 'Growth',
      fitWord: 'Good',
      fitText: 'A good fit',
      coverageText: 'Covers your plan',
      isPick: true,
    },
  ],
  why: ['Growth acts on Local search and watches Reviews.'],
  tooSmall: false,
  disclaimer: 'A suggestion, not a promise.',
};
const base = {
  schemaVersion: '1.0',
  switchOn: true,
  recommendation,
  source: {
    componentKind: 'PLAN',
    outputId: 'o-9',
    declaredAt: '2026-12-10T00:00:00Z',
    relationship: 'TRIAL',
    sourceTrialId: 't-1',
  },
};

describe('package fit reader', () => {
  it('an unhired owner gets the producer pick and its reasons', () => {
    const view = parsePackageFit({
      ...base,
      state: 'RECOMMENDED',
      hiredPackageCode: null,
      hiredFit: null,
      limitations: [],
    });
    expect(view.state).toBe('RECOMMENDED');
    expect(pickedFit(view)?.packageCode).toBe('GROWTH');
    expect(reasonsToShow(view)).toEqual(recommendation.why);
    expect(view.source?.relationship).toBe('TRIAL');
  });

  it('an early hire on the pick is consistent and shows no reasons to change', () => {
    const view = parsePackageFit({
      ...base,
      state: 'CONSISTENT',
      hiredPackageCode: 'GROWTH',
      hiredFit: recommendation.fits[1],
      hiredPackageBasis: 'BILLING_CURRENT',
      limitations: [],
    });
    expect(view.state).toBe('CONSISTENT');
    expect(view.hiredFit?.fitText).toBe('A good fit');
    expect(view.hiredPackageIsAsQuoted).toBe(false);
    expect(view.hiredPackageBasis).toBe('BILLING_CURRENT');
    expect(reasonsToShow(view)).toEqual([]);
  });

  it('before billing has a plan the quote is shown as such (S08 current entitlement)', () => {
    const view = parsePackageFit({
      ...base,
      state: 'CONSISTENT',
      hiredPackageCode: 'GROWTH',
      hiredFit: recommendation.fits[1],
      hiredPackageBasis: 'QUOTED_BEFORE_BILLING_STARTS',
      limitations: ['HIRED_PACKAGE_IS_THE_ONE_QUOTED_AT_HIRE'],
    });
    expect(view.hiredPackageIsAsQuoted).toBe(true);
  });

  it('an unreadable billing record is not assessed, never a pass (S08)', () => {
    const view = parsePackageFit({
      ...base,
      state: 'HIRED_PACKAGE_NOT_ASSESSED',
      hiredPackageCode: null,
      hiredPackageBasis: 'BILLING_UNREADABLE',
    });
    expect(view.state).toBe('HIRED_PACKAGE_NOT_ASSESSED');
    expect(view.hiredPackageCode).toBe('');
    expect(view.hiredPackageBasis).toBe('BILLING_UNREADABLE');
  });

  it('a differing hire carries the server reasons and its own fit words, with no direction computed', () => {
    const view = parsePackageFit({
      ...base,
      state: 'DIFFERS',
      hiredPackageCode: 'STARTER',
      hiredFit: recommendation.fits[0],
      limitations: [],
    });
    expect(view.state).toBe('DIFFERS');
    expect(view.hiredFit?.name).toBe('Starter');
    expect(reasonsToShow(view)).toEqual(recommendation.why);
    expect(Object.keys(view)).not.toEqual(expect.arrayContaining(['direction', 'upgrade', 'downgrade']));
  });

  it('a fit word that carries a digit is dropped', () => {
    const view = parsePackageFit({
      ...base,
      state: 'CONSISTENT',
      hiredPackageCode: 'G',
      hiredFit: { packageCode: 'G', name: 'G', fitText: '90% fit', coverageText: 'x' },
    });
    expect(view.hiredFit?.fitText).toBe('');
  });

  it('switch off, an unknown state or an unreadable answer is not available and never a pass', async () => {
    expect(parsePackageFit({ switchOn: false })).toEqual(noPackageFit);
    expect(parsePackageFit({ ...base, state: 'MADE_UP' })).toEqual(noPackageFit);
    expect(
      parsePackageFit({ switchOn: true, state: 'NO_RECOMMENDATION_YET', recommendation: null }).recommendation
    ).toBeNull();
    const failing = jest.fn().mockRejectedValue(new Error('down'));
    expect(await loadPackageFit('r', failing as unknown as typeof fetch)).toEqual(noPackageFit);
    const ok = jest.fn().mockResolvedValue({ ok: true, json: async () => ({ ...base, state: 'RECOMMENDED' }) });
    expect((await loadPackageFit('r/1', ok as unknown as typeof fetch)).state).toBe('RECOMMENDED');
    expect(ok.mock.calls[0][0]).toBe('/api/relationships/r%2F1/package-fit');
  });
});
