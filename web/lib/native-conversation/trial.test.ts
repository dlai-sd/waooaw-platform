// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.1 to §6.8; ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R031, WC220-R033, WC220-R034)
// Constitutional basis: C-001, C-059, C-101

import { parseOutputsResponse, outputCapabilities } from './outputs';
import { readGoals, readProfile, goalsAreConfirmed } from './panels';
import {
  currentHireStep,
  formatDay,
  hireHref,
  noTrialFacts,
  readConfirmOutcome,
  readHirePlan,
  readHireStart,
  readTrialStatus,
  readTrialStory,
} from './trial';
import { readPlan, readPreview, readStoryBody, wordOnly } from './trial-outputs';

const base = (componentKind: string, data: Record<string, unknown>) => ({ outputId: '1', componentId: 'c', componentKind, kindVersion: 1, data });
const TRIAL_ID = '2b9d7e3a-0000-4000-8000-000000000002';

describe('the trial answers of the Business Platform', () => {
  const status = {
    relationshipId: 'r-1',
    switchOn: true,
    trial: {
      trialId: TRIAL_ID,
      status: 'active',
      billingReadable: true,
      startedAt: '2026-12-27T09:30:00Z',
      endsAt: '2027-01-10T09:30:00Z',
      endsOn: '2027-01-10',
      daysLeft: 4,
      hireStep: { offered: true, reason: null, plainMessage: null, fromTrialId: TRIAL_ID },
      retention: { retainUntil: '2027-04-10T00:00:00Z', retentionDays: 90, state: 'KEPT', canReturn: true, offerApplies: false, plainMessage: 'Kept.' },
      secret: 'x',
    },
    tokens: 'no',
  };

  it('reads days left, status, dates, the hire step and the retention, and ignores what it does not know', () => {
    const trial = readTrialStatus(status);
    expect(trial).toMatchObject({ status: 'ACTIVE', billingReadable: true, daysLeft: 4, endsOn: '2027-01-10' });
    expect(trial?.hireStep).toEqual({ offered: true, reason: '', plainMessage: '', fromTrialId: TRIAL_ID });
    expect(trial?.retention).toMatchObject({ retentionDays: 90, canReturn: true, offerApplies: false });
    expect(JSON.stringify(trial)).not.toMatch(/secret|tokens/);
  });

  it('answers nothing when the Founder switch is off, and never invents a date', () => {
    expect(readTrialStatus({ relationshipId: 'r-1', switchOn: false })).toBeNull();
    expect(readTrialStory({ relationshipId: 'r-1', switchOn: false })).toBeNull();
    expect(readHireStart({ switchOn: false })).toBeNull();
    expect(readHirePlan({ switchOn: false })).toBeNull();
    expect(readTrialStatus('nope')).toBeNull();
    expect(readTrialStatus({ switchOn: true, trial: { status: 'WEIRD', daysLeft: 'soon' } })).toMatchObject({ status: '', daysLeft: null, endsOn: '' });
  });

  it('reads the story with its evidence, limits and sources, and nothing when it is not available', () => {
    const story = readTrialStory({
      switchOn: true,
      available: true,
      phase: 'END',
      daysLeft: 0,
      endsAt: '2027-01-10T09:30:00Z',
      hireStep: { offered: false, reason: 'RETENTION_ENDED', plainMessage: 'Not kept.' },
      story: { componentKind: 'STORY', state: 'WAITING_ON_YOU', data: { lines: [{ kind: 'OBSERVED', text: 'a', evidenceRef: 'e1' }, { text: 'b' }], next: [{ text: 'n' }], limits: ['l'] }, sources: [{ label: 'S', asOf: '2027-01-03', evidenceRef: 'e1' }] },
    });
    expect(story?.phase).toBe('END');
    expect(story?.story?.lines.map((line) => line.text)).toEqual(['a']);
    expect(story?.story).toMatchObject({ next: ['n'], limits: ['l'], waiting: true });
    expect(story?.hireStep).toMatchObject({ offered: false, reason: 'RETENTION_ENDED' });
    expect(readTrialStory({ switchOn: true, available: false, story: null })?.story).toBeNull();
    expect(readStoryBody({ componentKind: 'STORY', data: { lines: [{ text: 'b' }] } })).toBeNull();
  });

  it('reads the hire start, with its offer disclosure and where the time came from, and the plan to confirm', () => {
    const start = readHireStart({ switchOn: true, hireStart: { available: true, hireStartedAt: '2027-01-12T10:00:00Z', hireStartedOn: '2027-01-12', source: 'SERVER_FALLBACK', fromTrial: true, offerDisclosure: { ruleKey: 'k', appliesIf: 'if', statedDays: 14, applies: false } } });
    expect(start).toMatchObject({ hireStartedOn: '2027-01-12', source: 'SERVER_FALLBACK', fromTrial: true });
    expect(start?.offer).toEqual({ ruleKey: 'k', appliesIf: 'if', statedDays: 14, applies: false });
    const plan = readHirePlan({ switchOn: true, plan: { trialHire: true, relationshipState: 'ACTIVE', readyToConfirm: true, goal: { goal: 'A goal' }, planDigest: 'sha256:abc', confirmed: false, plainMessage: 'Waiting.' } });
    expect(plan).toMatchObject({ trialHire: true, readyToConfirm: true, goalText: 'A goal', planDigest: 'sha256:abc', confirmed: false });
  });

  it('reads the outcome of the confirmation from a 200, a 404 or a 409, and nothing else as a confirmation', () => {
    expect(readConfirmOutcome({ result: { outcome: 'CONFIRMED', plainMessage: 'ok' } }).outcome).toBe('CONFIRMED');
    expect(readConfirmOutcome({ result: { outcome: 'PAYMENT_NOT_CONFIRMED_YET' } }).outcome).toBe('PAYMENT_NOT_CONFIRMED_YET');
    expect(readConfirmOutcome({ result: { outcome: 'PLAN_DIGEST_MISMATCH' } }).outcome).toBe('PLAN_DIGEST_MISMATCH');
    expect(readConfirmOutcome({ result: { outcome: 'SOMETHING_NEW' } }).outcome).toBe('UNKNOWN');
    expect(readConfirmOutcome(null).outcome).toBe('UNKNOWN');
  });

  it('takes the hire step from the story first and the status after', () => {
    const closed = { offered: false, reason: 'HIRING_NOT_OPEN', plainMessage: 'No.', fromTrialId: '' };
    const open = { offered: true, reason: '', plainMessage: '', fromTrialId: TRIAL_ID };
    expect(currentHireStep(noTrialFacts)).toBeNull();
    const withStatus = { ...noTrialFacts, status: readTrialStatus(status) };
    expect(currentHireStep(withStatus)).toEqual(open);
    expect(currentHireStep({ ...withStatus, story: { available: true, phase: 'END', daysLeft: 0, endsAt: '', hireStep: closed, story: null } })).toEqual(closed);
  });
});

describe('the one path to hire', () => {
  const defaults = { professionalType: 'LEGAL_PRO', professionalVersion: '1.2.0', slug: 'legal-pro' };
  const offered = { offered: true, reason: '', plainMessage: '', fromTrialId: TRIAL_ID };

  it('links the delivered hire page to the trial, from parts that match the delivered patterns only', () => {
    expect(hireHref(offered, defaults)).toBe(`/marketplace/legal-pro?professionalType=LEGAL_PRO&version=1.2.0&intent=hire&fromTrial=${TRIAL_ID}`);
    expect(hireHref({ ...offered, fromTrialId: 'not-an-id' }, defaults)).not.toContain('fromTrial');
    expect(hireHref(offered, { ...defaults, slug: '../admin' })).toBeNull();
    expect(hireHref(offered, { ...defaults, professionalType: 'lower' })).toBeNull();
    expect(hireHref(offered, { ...defaults, professionalVersion: '1.2' })).toBeNull();
  });

  it('offers no link when the step is not offered, none without the delivered parts, and none when nothing is known', () => {
    expect(hireHref({ ...offered, offered: false }, defaults)).toBeNull();
    expect(hireHref(offered, undefined)).toBeNull();
    expect(hireHref(null, defaults)).toBeNull();
  });

  it('shows a date in India time in the reader language, and an unreadable date as it was sent', () => {
    expect(formatDay('2027-03-30T20:00:00Z', 'en')).toMatch(/31/);
    expect(formatDay('', 'en')).toBe('');
    expect(formatDay('next week', 'en')).toBe('next week');
  });
});

describe('the declaration shapes of pack 9 section 6.7', () => {
  it('asks the server for the four new kinds, so none arrives as a fallback block', () => {
    for (const kind of ['PUZZLE:1', 'GOALS:1', 'PROFILE:1', 'PLAN:1', 'PREVIEW:1']) expect(outputCapabilities).toContain(kind);
    expect(parseOutputsResponse({ outputs: [], tabs: {}, trial: { daysLeft: 3 } })).not.toHaveProperty('trial');
  });

  it('reads a GOALS declaration, and the stage CONFIRMED with a goal as "goals confirmed"', () => {
    const goals = readGoals(base('GOALS', { stage: 'CONFIRMED', goals: [{ goalId: 'g', text: 't', status: 'CONFIRMED', howLikely: { word: 'A_STRETCH', basisText: 'b' }, range: null, oneQuestion: { text: 'q' }, needs: ['n'], reframe: { text: 'r' } }], confirmation: { text: 'c' } }));
    expect(goals?.goals[0]).toMatchObject({ confirmed: true, thin: true, question: 'q', reframe: 'r', basis: 'b', likelihood: 'A_STRETCH', rangeWords: '' });
    expect(goalsAreConfirmed(goals)).toBe(true);
    expect(goalsAreConfirmed(readGoals(base('GOALS', { stage: 'CONFIRMED', goals: [] })))).toBe(false);
    expect(goalsAreConfirmed(readGoals(base('GOALS', { stage: 'PROPOSED', goals: [{ goalId: 'g' }] })))).toBe(false);
  });

  it('reads a PROFILE declaration: states, ranges, evidence counts, modes, the leak and the recommendation words', () => {
    const profile = readProfile(
      base('PROFILE', {
        state: 'READY',
        level: { low: 1, high: 3, scaleMax: 5, words: 'w', confidenceWord: 'POSSIBLE' },
        dimensions: [{ dimensionId: 'fp', name: 'D', rating: { low: 2, high: 3, words: 'x' }, ratingText: 'x', evidenceCounts: { outside: 2, inside: 1, connected: 1 }, signals: [{ signalId: 's', label: 'S', mode: 'CONNECTED', rating: { low: 1, high: 1 }, readText: 'r', source: 'src', asOf: '2027-01-03', lift: 'l' }, { signalId: 't', label: 'T', mode: 'INSIDE', rating: { low: 0, high: 5, words: 'any' } }], isLeak: false }, { dimensionId: 'aq', name: 'A', rating: null }],
        leak: { dimensionId: 'aq', text: 'leak' },
        recommendation: { recommendedCode: 'B', fits: [{ packageCode: 'A', name: 'a', fitWord: 'NOT_REALISTIC_YET', fitText: 'x', coverageText: 'c' }, { packageCode: 'B', name: 'b', fitWord: 'POSSIBLE' }], why: ['w'], tooSmall: true, tooSmallText: 'small', disclaimer: 'd' },
      })
    );
    expect(profile?.state).toBe('READY');
    expect(profile?.dimensions[0]).toMatchObject({ dimId: 'fp', rated: true, low: 2, high: 3, outside: 3, inside: 1, leak: false });
    expect(profile?.dimensions[0].signals.map((signal) => [signal.mode, signal.locked, signal.source])).toEqual([['conn', false, 'src · 2027-01-03'], ['in', true, '']]);
    expect(profile?.dimensions[0].signals[1].estimate).toBe('any');
    expect(profile?.dimensions[1]).toMatchObject({ rated: false, leak: true });
    expect(profile?.recommendation?.packages.map((item) => [item.packageCode, item.pick])).toEqual([['A', false], ['B', true]]);
    expect(profile?.recommendation).toMatchObject({ why: ['w'], tooSmallText: 'small', disclaimer: 'd' });
    expect(profile?.recommendation?.packages.every((item) => item.priceInclGstPaise === null)).toBe(true);
    expect(profile?.level).toMatchObject({ of: 5, confidence: 'POSSIBLE' });
  });

  it('reads PLAN and PREVIEW, and never a goals-only declaration as a plan or an older version at all', () => {
    expect(readPlan({ ...base('PLAN', { goals: [] }) })).toBeNull();
    expect(readPlan({ ...base('PLAN', { goalLine: 'x' }), kindVersion: 2 })).toBeNull();
    const plan = readPlan(base('PLAN', { goalLine: 'g', horizon: { days: 90, text: '90 days' }, likelihood: { word: 'POSSIBLE' }, tracks: [{ trackRef: 'TRACK_X', dimensionId: 'fp', label: 'L', level: 'WATCHING', reasonText: null }], needsFromUs: ['a'], curve: [{ monthIndex: 1, month: null, seasonText: 's' }] }));
    expect(plan).toMatchObject({ horizon: '90 days', likelihood: 'POSSIBLE', needsFromUs: ['a'] });
    expect(plan?.tracks[0]).toMatchObject({ targetId: 'fp', level: 'WATCHING' });
    expect(readPlan(base('PLAN', { goalLine: 'x', likelihood: { word: '70% sure' } }))?.likelihood).toBe('');
    expect(readPreview(base('PREVIEW', { week: [], drafts: [] }))).toBeNull();
    const preview = readPreview(base('PREVIEW', { week: [{ day: 1, channelLabel: 'C', themeText: 't', itemId: null }], drafts: [{ itemId: 'pv_1', title: 'T', text: 'x', claimsCheck: 'PASSED', fitCheck: 'PASSED' }] }));
    expect(preview?.drafts[0].itemId).toBe('pv_1');
    expect(preview?.week[0].itemId).toBe('');
    expect(wordOnly('Possible')).toBe('Possible');
  });
});
