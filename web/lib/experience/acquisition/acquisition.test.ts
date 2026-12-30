// covers S03 M02-A01-01, M03-A01-01, P02-A01-01, D03-01, J01-01, ADD-01;
// S08 M02-A11-01, M02-A11-02, M03-A02-01, M03-A03-01, M03-A04-01, M03-A05-01, M03-A06-01, M03-A07-01, M03-A07-03, M03-A08-01, M03-A08-02,
// P02-A04-01..03, P02-A04-03, M03-A05-02, P02-A05-02..04, D05-01..03, R02-01, ADD-04..08
import type { CardPackage } from '@/lib/native-conversation/packages';
import { parsePackageFit } from '@/lib/native-conversation/package-fit';
import { readProfile } from '@/lib/native-conversation/panels';
import { acquisitionCopy } from './copy';
import { claimsEmployment, readStartOutcome } from './entry';
import { fitView, readCapacity } from './fit';
import { profileSubject, profileView } from './profile';

const { copy } = acquisitionCopy('en');

describe('free profiling entry (S03)', () => {
  it('needs no payment and its wording never claims employment (ADD-01, J01-01)', () => {
    const wording = Object.entries(copy)
      .filter(([key]) => key.startsWith('free'))
      .map(([, value]) => value);
    expect(wording.some(claimsEmployment)).toBe(false);
    expect(copy.freeNoPayment).toMatch(/no payment/i);
    expect(claimsEmployment('Your new employee is ready')).toBe(true);
  });

  it('reads admission as the server states it: queued words, closed, sign-in, registration, started', () => {
    expect(readStartOutcome(202, { queuedAdmission: { plainMessage: 'Waiting for room.', position: 3 } })).toEqual({
      kind: 'QUEUED',
      message: 'Waiting for room.',
      position: 3,
    });
    expect(readStartOutcome(409, { title: 'Not open yet.' })).toEqual({ kind: 'CLOSED', message: 'Not open yet.' });
    expect(readStartOutcome(409, { code: 'REGISTRATION_REQUIRED', title: 'x' })).toEqual({ kind: 'REGISTER' });
    expect(readStartOutcome(401, {})).toEqual({ kind: 'SIGNED_OUT' });
    expect(readStartOutcome(200, { resumePath: '//evil.example' })).toEqual({
      kind: 'STARTED',
      resumePath: '/professionals/mine',
    });
    expect(readStartOutcome(503, null)).toEqual({ kind: 'FAILED' });
  });
});

const profileDeclaration = (over: Record<string, unknown> = {}) =>
  ({
    outputId: '0011',
    componentId: 'profile',
    componentKind: 'PROFILE',
    kindVersion: 1,
    data: {
      state: 'READY',
      level: { low: 1, high: 3, scaleMax: 5, words: 'Early', confidenceWord: 'Possible' },
      dimensions: [
        {
          dimensionId: 'd1',
          name: 'Local search',
          rating: { low: 1, high: 2 },
          ratingText: 'Basic',
          signals: [{ signalId: 's', label: 'Listing', readText: 'Listing found' }],
        },
        { dimensionId: 'd2', name: 'Reviews', signals: [] },
      ],
      limits: ['I cannot see paid ads'],
      question: 'Which area matters most?',
      ...over,
    },
  }) as never;

describe('profile (S08)', () => {
  it('keeps completeness, maturity and fit apart and computes none of them (ADD-04, ADD-08, R02-01)', () => {
    const profile = readProfile(profileDeclaration());
    const view = profileView(profile, { progress: { inPlace: 4, total: 9 } } as never);
    expect(view.completeness).toEqual({ done: 4, total: 9 });
    expect(view.maturity).toEqual({ kind: 'RANGE', low: 1, high: 3, of: 5, word: 'Early', confidence: 'Possible' });
    expect(Object.keys(view)).not.toEqual(expect.arrayContaining(['fit', 'quote', 'price']));
  });

  it('an unrated dimension is uncertain and a waiting profile gives no maturity at all (M03-A02-01, P02-A04-02)', () => {
    const view = profileView(readProfile(profileDeclaration()), null);
    expect(view.dimensions[1]).toMatchObject({ rated: false });
    const waiting = profileView(readProfile(profileDeclaration({ state: 'NOT_READY' })), null);
    expect(waiting).toMatchObject({ state: 'WAITING', maturity: { kind: 'UNKNOWN' }, dimensions: [] });
    expect(profileView(null, null).state).toBe('ABSENT');
  });

  it('a profile with no recommendation or quote is a full profile (ADD-05)', () => {
    const view = profileView(readProfile(profileDeclaration()), null);
    expect(view.state).toBe('READY');
    expect(view.dimensions).toHaveLength(2);
  });

  it('maturity is the declaration range and does not move with how many facts or mentions are listed (P02-A04-03)', () => {
    type Mutable = { data: { dimensions: { signals: unknown[] }[] } };
    const noEvidence = profileDeclaration() as unknown as Mutable;
    noEvidence.data.dimensions[0].signals = [];
    const crowded = profileDeclaration() as unknown as Mutable;
    crowded.data.dimensions[0].signals = Array.from({ length: 12 }, (_, index) => ({
      signalId: `s${index}`,
      label: 'Mention',
      readText: 'Mentioned again',
    }));
    expect(profileView(readProfile(crowded as never), null).maturity).toEqual(
      profileView(readProfile(noEvidence as never), null).maturity
    );
  });

  it('binds a chosen dimension to the declaration version (M03-A04-01)', () => {
    expect(profileSubject({ outputId: '0011' } as never, 'd1')).toEqual({ subjectId: 'd1', subjectVersion: '0011' });
  });
});

const packages = [
  { packageCode: 'STARTER', displayName: 'Starter', priceInclGstPaise: 100000, billingPeriodDays: 30, components: [] },
  { packageCode: 'GROWTH', displayName: 'Growth', priceInclGstPaise: 250000, billingPeriodDays: 30, components: [] },
] as CardPackage[];
const fits = [
  {
    packageCode: 'STARTER',
    name: 'Starter',
    fitWord: 'Tight',
    fitText: 'A tight fit',
    coverageText: 'Basics',
    isPick: false,
  },
  {
    packageCode: 'GROWTH',
    name: 'Growth',
    fitWord: 'Good',
    fitText: 'A good fit',
    coverageText: 'Your plan',
    isPick: true,
  },
];
const wire = (state: string, hired: string | null, pick = 'GROWTH') => ({
  switchOn: true,
  state,
  hiredPackageCode: hired,
  recommendation: {
    recommendedCode: pick,
    fits: fits.map((f) => ({ ...f, isPick: f.packageCode === pick })),
    why: ['Because of the plan'],
    disclaimer: 'Suggestion only',
  },
  hiredFit: fits.find((f) => f.packageCode === hired) ?? null,
  source: { componentKind: 'PROFILE', outputId: 'o', declaredAt: 'd', relationship: 'TRIAL', sourceTrialId: 't' },
  limitations: [],
});

describe('package fit (S08)', () => {
  it('an unhired owner gets the pick with its reasons and the price list price (D05-01, M03-A05-01)', () => {
    const view = fitView(parsePackageFit(wire('RECOMMENDED', null)), packages);
    expect(view).toMatchObject({ kind: 'PICK', fromTrial: true, reasons: ['Because of the plan'] });
    expect((view as { pick: { priceInclGstPaise: number } }).pick.priceInclGstPaise).toBe(250000);
  });

  it('an early hire on the pick is validated (D05-02, M03-A06-01)', () => {
    expect(fitView(parsePackageFit(wire('CONSISTENT', 'GROWTH')), packages).kind).toBe('VALIDATED');
  });

  it('a larger pick is a justified upgrade with the server reasons, and no plan is changed (D05-02, M03-A07-03, P02-A05-03)', () => {
    const view = fitView(parsePackageFit(wire('DIFFERS', 'STARTER', 'GROWTH')), packages);
    expect(view).toMatchObject({ kind: 'UPGRADE', reasons: ['Because of the plan'] });
    expect((view as { pick: { priceInclGstPaise: number } }).pick.priceInclGstPaise).toBe(250000);
  });

  it('never puts a smaller package to a customer who has hired, nor when the order is unknown (D05-03, M03-A08-01)', () => {
    const smaller = fitView(parsePackageFit(wire('DIFFERS', 'GROWTH', 'STARTER')), packages);
    expect(smaller.kind).toBe('HIRED_ONLY');
    expect(JSON.stringify(smaller)).not.toContain('Starter');
    expect(fitView(parsePackageFit(wire('DIFFERS', 'STARTER', 'GROWTH')), []).kind).toBe('HIRED_ONLY');
  });

  it('unknown fit asks for evidence and asserts none; unavailable and not-assessed are never a pass (ADD-06, M02-A11-01)', () => {
    expect(
      fitView(
        parsePackageFit({ switchOn: true, state: 'NO_RECOMMENDATION_YET', recommendation: null }),
        packages,
        'Which area?'
      )
    ).toEqual({ kind: 'UNKNOWN', question: 'Which area?' });
    expect(fitView(parsePackageFit({ switchOn: false }), packages).kind).toBe('UNAVAILABLE');
    expect(fitView(parsePackageFit(wire('HIRED_PACKAGE_NOT_ASSESSED', 'GROWTH')), packages).kind).toBe('NOT_ASSESSED');
  });

  it('reads the wallet as the server gives it and invents no capacity (M03-A07-01, P02-A05-04)', () => {
    expect(
      readCapacity({ components: [{ componentId: 'c', label: 'Posts', remaining: 3, quantity: 10 }, { label: 'bad' }] })
    ).toEqual([{ componentId: 'c', label: 'Posts', remaining: 3, quantity: 10 }]);
    expect(readCapacity({})).toBeNull();
  });

  it('promises no outcome, price or capacity of its own (ADD-07)', () => {
    expect(copy.fitNoPromise).toMatch(/not a promise/i);
    expect(Object.values(copy).join(' ')).not.toMatch(/guarantee|₹|\d{2,}%/);
  });
});
