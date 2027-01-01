// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7; ai-native-trial-end-hire-and-handoff-build-pack.md §6.2 to §6.6 (WC220-R024, WC220-R029, WC220-R030, WC220-R031, WC220-R032, WC220-R033, WC220-R034, WC220-R035)
// Constitutional basis: C-001, C-059, C-101

import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { currentActiveTab, currentPointTarget, setPointTarget, subscribeTurnRequest } from '@/lib/conversation-events';
import { fillCopy, nativeCopy } from '@/lib/native-conversation/copy';
import { type OutputsResponse, parseOutputsResponse } from '@/lib/native-conversation/outputs';
import { parsePackages } from '@/lib/native-conversation/packages';
import {
  type NativeTrialFacts,
  noTrialFacts,
  readHirePlan,
  readHireStart,
  readTrialStatus,
  readTrialStory,
} from '@/lib/native-conversation/trial';
import { trialCopyCatalogues } from '@/lib/native-conversation/trial-copy';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { NativeWorkspace } from './NativeWorkspace';

// A second agent (a small legal practice) with nothing of the first one's domain: every view is drawn from its declaration.
const declare = (
  outputId: string,
  componentId: string,
  componentKind: string,
  data: Record<string, unknown>,
  extra: Partial<OutputDeclaration> = {}
): OutputDeclaration => ({
  outputId,
  componentId,
  componentKind,
  kindVersion: 1,
  data,
  ...extra,
});

const puzzle = declare('0001', 'intake', 'PUZZLE', {
  phase: 'OPEN',
  categories: [{ categoryId: 'matter', label: 'Our matter', optional: false, hueIndex: 1 }],
  pieces: [
    {
      pieceId: 'kind',
      categoryId: 'matter',
      label: 'Kind of matter',
      needed: true,
      weight: 1,
      state: 'CONFIRMED',
      value: 'Tenancy',
      basis: null,
      sourceLine: '',
    },
  ],
  links: [],
  progress: { inPlace: 1, total: 1, neededDone: 1, neededOf: 1 },
  recent: { landed: [], found: [], completed: [] },
});

const goal = (overrides: Record<string, unknown> = {}) => ({
  goalId: 'g_files',
  measureId: 'files',
  text: 'Close 12 files a month',
  status: 'PROPOSED',
  statusText: 'Proposed, not locked',
  target: { amount: 12, kind: 'COUNT', text: 'Close 12 files a month' },
  byWhen: { horizonDays: 90, text: 'In 3 months' },
  whereNow: { state: 'OWNER_CONFIRMED', text: 'About 7 now, in our own words' },
  fit: 'POSSIBLE',
  fitWord: 'Possible',
  basis: 'JUDGEMENT',
  reasons: [
    { text: 'We closed files steadily over the last months', evidenceRef: 'ev_closed' },
    { text: 'Our notices show a regular flow of new matters', evidenceRef: 'ev_notices' },
  ],
  assumptions: [
    { id: 'a_team', text: 'Two of us handle every file', pieceId: 'kind' },
    { id: 'a_hours', text: 'Our working hours stay the same', pieceId: null },
  ],
  whatWouldChange: [
    { lever: 'TIME', text: 'A longer stretch than three months' },
    { lever: 'CONNECTION', text: 'Reading our own file list' },
  ],
  firstSteps: [{ text: 'Share the list of our open files' }],
  question: {
    pieceId: 'kind',
    text: 'Which kind of matter takes us longest?',
    reasonKey: 'ask.reason.kind',
    skippable: true,
  },
  needs: ['The list of our open files'],
  evidence: { quote: 'We want to close 12 files a month.', source: 'OWNER_WORDS' },
  reframe: null,
  locked: false,
  ...overrides,
});

const goals = (stage = 'PROPOSED', list: unknown[] = [goal()]) =>
  declare(
    '0010',
    'OUR_GOALS',
    'GOALS',
    { stage, goals: list, confirmation: { state: 'ASKED', text: 'Waiting for us to confirm. Nothing is locked.' } },
    { state: 'DRAFT' }
  );

const dimension = (overrides: Record<string, unknown> = {}) => ({
  dimensionId: 'fp',
  name: 'Our filings',
  trackRef: 'TRACK_FILINGS',
  rating: { low: 2, high: 3, scaleMax: 5, words: 'Patchy to Steady' },
  ratingText: 'Patchy to Steady',
  evidenceCounts: {
    outside: 1,
    inside: 1,
    connected: 0,
    outsideText: 'seen from outside',
    insideText: 'need a connection',
  },
  signals: [
    {
      signalId: 'notices',
      label: 'Open notices',
      mode: 'OUTSIDE',
      rating: { low: 3, high: 3, words: 'Steady' },
      readText: 'Read from our public notices',
      evidence: 'Read from our public notices',
      source: 'Court site',
      asOf: '2027-01-03',
      lift: 'A weekly list',
    },
    {
      signalId: 'diary',
      label: 'Our private diary',
      mode: 'INSIDE',
      rating: { low: 0, high: 5, words: 'anywhere on the scale' },
      readText: 'Needs a read-only connection',
      evidence: '',
      source: '',
      asOf: '',
    },
  ],
  isLeak: true,
  ...overrides,
});

const recommendation = {
  recommendedCode: 'S1',
  pickText: 'Our pick',
  fits: [
    {
      packageCode: 'S1',
      name: 'Declared name',
      fitWord: 'FAIRLY_SURE',
      fitText: 'Fairly sure',
      coverageWord: 'ALL',
      coverageText: 'Covers all our tracks',
      isPick: true,
      why: ['It covers every track we asked for'],
    },
    {
      packageCode: 'S2',
      name: 'Bigger',
      fitWord: 'VERY_SURE',
      fitText: 'Very sure',
      coverageWord: 'ALL',
      coverageText: 'Covers all our tracks',
      isPick: false,
      why: [],
    },
  ],
  why: ['I can act on: Our filings'],
  tooSmall: false,
  tooSmallText: null,
  disclaimer: 'The goal is ours and WAOOAW promises no number. A package is chosen by us, in our own time.',
  benchmarkNote:
    'This is a starting point from similar businesses, and our own results may differ, so we will check it together.',
};

const profile = (data: Record<string, unknown> = {}) =>
  declare(
    '0030',
    'OUR_BUSINESS_PROFILE',
    'PROFILE',
    {
      state: 'READY',
      intro: 'This is where we stand, read from what anyone can see.',
      requirements: [],
      level: {
        low: 1,
        high: 3,
        scaleMax: 5,
        words: 'Occasional to Steady',
        confidenceWord: 'POSSIBLE',
        confidenceText: 'Possible',
      },
      dimensions: [dimension()],
      leak: {
        dimensionId: 'fp',
        text: 'Our biggest leak looks like Our filings',
        confidenceWord: 'POSSIBLE',
        confidenceText: 'Possible',
      },
      recommendation,
      calibrationText: 'Ranges are estimates and still being calibrated.',
      ...data,
    },
    { state: 'DRAFT' }
  );

const plan = declare(
  '0020',
  'OUR_90_DAYS',
  'PLAN',
  {
    label: 'PROPOSAL',
    labelText: 'A proposal, nothing is locked',
    locked: false,
    goalLine: 'Close 12 files a month',
    horizon: { days: 90, text: '90 days' },
    tracks: [
      {
        trackRef: 'TRACK_FILINGS',
        dimensionId: 'fp',
        label: 'Our filings',
        level: 'ACTING',
        levelText: 'We act on this',
        reasonText: null,
        needs: ['A list'],
      },
      {
        trackRef: 'TRACK_NOTICES',
        dimensionId: 'rp',
        label: 'Our notices',
        level: 'WATCHING',
        levelText: 'We watch and advise',
        reasonText: 'What it needs is not offered yet, so I only watch and advise. I will say this once.',
        needs: [],
      },
      {
        trackRef: 'TRACK_ARBITRATION',
        dimensionId: 'lg',
        label: 'Our arbitration',
        level: 'OFF',
        levelText: 'Not in our plan',
        reasonText: null,
        needs: [],
      },
    ],
    range: { low: 8, high: 14, unit: 'count', horizonDays: 90 },
    rangeWords: 'Somewhere between 8 and 14 files a month, over 90 days',
    likelihood: { word: 'FAIRLY_SURE', text: 'Fairly sure' },
    basisWords: ['Our own words', 'A starting assumption for our kind of work'],
    calibrationText: 'Ranges are estimates and still being calibrated.',
    needsFromUs: ['The list of our open files'],
    curve: [
      {
        monthIndex: 1,
        month: '2027-01',
        low: 8,
        high: 14,
        seasonState: 'KNOWN',
        seasonText: 'Season is taken into account',
      },
      { monthIndex: 2, month: null, low: 8, high: 14, seasonState: 'UNKNOWN', seasonText: 'Season is not known yet' },
    ],
    recommendation,
  },
  { state: 'DRAFT' }
);

const preview = declare(
  '0040',
  'OUR_FIRST_WEEK',
  'PREVIEW',
  {
    label: 'PREVIEW',
    labelText: 'A preview only. Nothing is posted and nothing is used up.',
    published: false,
    consumesUnit: false,
    week: [
      {
        day: 1,
        date: '2027-01-04',
        channel: 'CLIENT_NOTE',
        channelLabel: 'Client note',
        themeText: 'Our hearing dates',
        itemId: 'pv_1',
      },
      {
        day: 2,
        date: '2027-01-05',
        channel: 'NEWSLETTER',
        channelLabel: 'Newsletter',
        themeText: 'Our quarter in files',
        itemId: null,
      },
    ],
    drafts: [
      {
        itemId: 'pv_1',
        day: 1,
        channel: 'CLIENT_NOTE',
        channelLabel: 'Client note',
        title: 'Hearing note',
        text: 'A short note about our hearing date.',
        claimsCheck: 'PASSED',
        fitCheck: 'PASSED',
        learnedFromUs: ['shorter notes'],
      },
    ],
    learned: ['I learned: shorter notes suit us.'],
  },
  { state: 'PREVIEW' }
);

const answer = (outputs: OutputDeclaration[], tabs: Record<string, string> = {}): OutputsResponse =>
  parseOutputsResponse({
    outputs,
    switchOn: true,
    tabs: { induct: 'APPROVED', goals: 'OPEN', operations: 'LOCKED', ...tabs },
  }) as OutputsResponse;

const TRIAL_ID = '2b9d7e3a-0000-4000-8000-000000000002';
const hireStep = (overrides: Record<string, unknown> = {}) => ({
  offered: true,
  reason: null,
  plainMessage: null,
  fromTrialId: TRIAL_ID,
  ...overrides,
});
const trialStatus = (overrides: Record<string, unknown> = {}) => ({
  relationshipId: 'r-1',
  switchOn: true,
  trial: {
    trialId: TRIAL_ID,
    status: 'ACTIVE',
    billingReadable: true,
    startedAt: '2026-12-27T09:30:00Z',
    endsAt: '2027-01-10T09:30:00Z',
    endsOn: '2027-01-10',
    daysLeft: 4,
    hireStep: hireStep(),
    retention: null,
    ...overrides,
  },
});
const trialStory = (overrides: Record<string, unknown> = {}) => ({
  relationshipId: 'r-1',
  switchOn: true,
  available: true,
  phase: 'DAY_10',
  daysLeft: 4,
  endsAt: '2027-01-10T09:30:00Z',
  hireStep: hireStep(),
  story: {
    componentKind: 'STORY',
    state: 'WAITING_ON_YOU',
    data: {
      lines: [
        {
          kind: 'OBSERVED',
          text: 'I read our public notices and found three that need a reply.',
          evidenceRef: 'obs_1',
        },
        { kind: 'OBSERVED', text: 'A line with no evidence is not shown.', evidenceRef: '' },
      ],
      next: [{ text: 'In our first month I would start with our filings and watch the rest.' }],
      limits: ['I will act on our filings and will not send anything without our yes'],
    },
    sources: [{ label: 'Court site', asOf: '2027-01-03', evidenceRef: 'obs_1' }],
  },
  ...overrides,
});
const hirePlan = (overrides: Record<string, unknown> = {}) => ({
  relationshipId: 'r-9',
  switchOn: true,
  plan: {
    trialHire: true,
    relationshipState: 'ACTIVE',
    readyToConfirm: true,
    goal: {
      goalId: TRIAL_ID,
      goal: 'Close 12 files a month',
      measure: 'files',
      status: 'PROPOSED',
      goalVersion: '1',
      verified: false,
    },
    planDigest: 'sha256:abcdef0123456789abcdef',
    confirmed: false,
    plainMessage: 'Our plan is waiting for our confirmation.',
    ...overrides,
  },
});
const hireStart = (overrides: Record<string, unknown> = {}) => ({
  relationshipId: 'r-9',
  switchOn: true,
  hireStart: {
    available: true,
    hireStartedAt: '2027-01-12T10:00:00Z',
    hireStartedOn: '2027-01-12',
    source: 'PROVIDER',
    fromTrial: true,
    offerDisclosure: {
      ruleKey: 'offer.trial_conversion_price',
      appliesIf: 'the payment is confirmed on or before the trial end',
      statedDays: 14,
      applies: true,
    },
    plainMessage: null,
    ...overrides,
  },
});

const facts = (raw: {
  status?: unknown;
  story?: unknown;
  hireStart?: unknown;
  hirePlan?: unknown;
}): NativeTrialFacts => ({
  ...noTrialFacts,
  status: readTrialStatus(raw.status),
  story: readTrialStory(raw.story),
  hireStart: readHireStart(raw.hireStart),
  hirePlan: readHirePlan(raw.hirePlan),
});

const defaults = { professionalType: 'LEGAL_PRO', professionalVersion: '1.2.0', slug: 'legal-pro' };

beforeEach(() => {
  window.matchMedia = ((query: string) => ({
    matches: query.includes('reduce'),
    media: query,
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
  })) as never;
  global.fetch = jest.fn().mockResolvedValue({ ok: false } as Response);
  setPointTarget(null, 'cleared');
});

const openTab = (name: RegExp) => fireEvent.click(screen.getByRole('tab', { name }));
const ready = { goals: 'CONFIRMED', operations: 'READY' };

describe('the GOALS declaration, judged in words (R024, R026, D14)', () => {
  it('draws the goal from the declaration: our words, the fit as a word, why I think so with sources, what I assume, what would change it and where we start', () => {
    render(<NativeWorkspace initial={answer([puzzle, goals()])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    expect(screen.getByText('Close 12 files a month')).toBeInTheDocument();
    expect(screen.getByText('Proposed · not locked')).toBeInTheDocument();
    expect(screen.getByText('In 3 months')).toBeInTheDocument();
    expect(screen.getByText('About 7 now, in our own words')).toBeInTheDocument();
    expect(screen.getByText('How it looks to me')).toBeInTheDocument();
    expect(screen.getByText('Possible')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Why I think so' })).toBeInTheDocument();
    expect(screen.getByText('We closed files steadily over the last months')).toBeInTheDocument();
    expect(screen.getByText('Source: ev_closed')).toBeInTheDocument();
    expect(screen.getByText('Source: ev_notices')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What I am assuming' })).toBeInTheDocument();
    expect(screen.getByText('Two of us handle every file')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What would change it' })).toBeInTheDocument();
    expect(screen.getByText('A longer stretch than three months')).toBeInTheDocument();
    expect(screen.getByText('More time')).toBeInTheDocument();
    expect(screen.getByText('A connection')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Where we start' })).toBeInTheDocument();
    expect(screen.getByText('Share the list of our open files')).toBeInTheDocument();
    expect(screen.getByText('The list of our open files')).toBeInTheDocument();
    expect(screen.getByText('“We want to close 12 files a month.”')).toBeInTheDocument();
    expect(screen.getByText('Waiting for us to confirm')).toBeInTheDocument();
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
    expect(screen.queryByText(/how likely|where it could land|what this rests on/i)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /approve|confirm|lock|submit/i })).not.toBeInTheDocument();
  });

  it('draws the one narrowing question as a highlighted line that points at the piece, or at the conversation when it names none', () => {
    const talk = goal({
      goalId: 'g_talk',
      text: 'More referrals',
      question: {
        pieceId: null,
        text: 'How do referrals reach us now?',
        reasonKey: 'ask.reason.referrals',
        skippable: false,
      },
    });
    render(
      <NativeWorkspace initial={answer([puzzle, goals('PROPOSED', [goal(), talk])])} locale="en" relationshipId="r-1" />
    );
    openTab(/Set our goals/);

    const atPiece = screen.getByRole('button', { name: 'Question: Which kind of matter takes us longest?' });
    expect(atPiece).toHaveClass('nt-gq');
    expect(within(atPiece).getByText('We can skip it if we prefer.')).toBeInTheDocument();
    fireEvent.click(atPiece);
    expect(currentPointTarget()).toMatchObject({
      outputId: '0001',
      targetId: 'kind',
      label: 'Question: Which kind of matter takes us longest?',
    });
    expect(atPiece).toHaveAttribute('aria-pressed', 'true');

    const inConversation = screen
      .getByText('The one thing that would help most: How do referrals reach us now?')
      .closest('.nt-gq') as HTMLElement;
    expect(inConversation.tagName).not.toBe('BUTTON');
    expect(within(inConversation).getByText('Answer in our conversation.')).toBeInTheDocument();
  });

  it('shows the evidence of each reason as a small source line the owner can point at, with no action button', () => {
    render(<NativeWorkspace initial={answer([puzzle, goals()])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    const reasons = screen.getAllByRole('button', { name: /^Reason:/ });
    expect(reasons).toHaveLength(2);
    for (const reason of reasons) {
      expect(reason).toHaveAttribute('type', 'button');
      expect(reason.querySelector('.nt-src')?.textContent).toMatch(/^Source: ev_/);
    }
    reasons[0].focus();
    expect(reasons[0]).toHaveFocus();
    fireEvent.click(reasons[0]);
    expect(currentPointTarget()).toMatchObject({
      outputId: '0010',
      targetId: 'g_files',
      label: 'Reason: We closed files steadily over the last months',
    });
    expect(screen.getByText('Pointing at: Reason: We closed files steadily over the last months')).toBeInTheDocument();
    expect(reasons[0]).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /Goal: Close 12 files a month/ })).toHaveAttribute(
      'aria-pressed',
      'false'
    );
    fireEvent.click(reasons[0]);
    expect(currentPointTarget()).toBeNull();
  });

  it('attaches an assumption to the next turn: at its piece when it names one, else at its goal, and says so in the pointing line', () => {
    render(<NativeWorkspace initial={answer([puzzle, goals()])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    const team = screen.getByRole('button', { name: 'Assumption: Two of us handle every file' });
    fireEvent.click(team);
    expect(currentPointTarget()).toMatchObject({
      outputId: '0001',
      targetId: 'kind',
      label: 'Assumption: Two of us handle every file',
    });
    expect(screen.getByText('Pointing at: Assumption: Two of us handle every file')).toBeInTheDocument();
    expect(team).toHaveAttribute('aria-pressed', 'true');

    const hours = screen.getByRole('button', { name: 'Assumption: Our working hours stay the same' });
    fireEvent.click(hours);
    expect(currentPointTarget()).toMatchObject({
      outputId: '0010',
      targetId: 'g_files',
      label: 'Assumption: Our working hours stay the same',
    });
    expect(team).toHaveAttribute('aria-pressed', 'false');
    expect(hours).toHaveAttribute('aria-pressed', 'true');
  });

  it('is a helpful state, never a dead end, when there is not enough to judge: what I can see, what I need, the question and a first step', () => {
    const thin = goal({
      goalId: 'g_thin',
      text: 'More referrals',
      fit: 'NOT_ENOUGH_TO_SAY',
      fitWord: 'Still taking shape',
      reasons: [{ text: 'Our notices show some new matters each month', evidenceRef: 'ev_notices' }],
      assumptions: [],
      whatWouldChange: [{ lever: 'FACT', text: 'How many referrals reach us in a usual month' }],
      firstSteps: [],
      question: {
        pieceId: null,
        text: 'How do referrals reach us now?',
        reasonKey: 'ask.reason.referrals',
        skippable: true,
      },
    });
    render(<NativeWorkspace initial={answer([puzzle, goals('PROPOSED', [thin])])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    expect(screen.getByText('Still taking shape')).toBeInTheDocument();
    expect(
      screen.getByText(
        /I cannot give a fair read yet\. Here is what I can already see, what I need, and where we can start\./
      )
    ).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What I can already see' })).toBeInTheDocument();
    expect(screen.getByText('Our notices show some new matters each month')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What I need' })).toBeInTheDocument();
    expect(screen.getByText('A fact from us')).toBeInTheDocument();
    expect(screen.getByText('How many referrals reach us in a usual month')).toBeInTheDocument();
    expect(screen.getByText('The one thing that would help most: How do referrals reach us now?')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Where we start' })).toBeInTheDocument();
    expect(
      screen.getByText('Tell me in the conversation how this goal stands today, in our own words.')
    ).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/not enough information/i);
  });

  it('still says what I will do when there is nothing yet to point at', () => {
    const bare = goal({
      goalId: 'g_bare',
      text: 'More referrals',
      fit: 'NOT_ENOUGH_TO_SAY',
      fitWord: '',
      reasons: [],
      assumptions: [],
      whatWouldChange: [],
      firstSteps: [],
      question: null,
    });
    render(<NativeWorkspace initial={answer([puzzle, goals('PROPOSED', [bare])])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    expect(screen.getByText('Still taking shape')).toBeInTheDocument();
    expect(screen.getByText('Nothing I can point at yet, so I will ask rather than guess.')).toBeInTheDocument();
    expect(
      screen.getByText('Tell me in the conversation how this goal stands today, in our own words.')
    ).toBeInTheDocument();
  });

  it('drops a fit that carries a figure, so no percentage or score is ever read as a likelihood, and ignores any old range', () => {
    const figures = goal({
      goalId: 'g_fig',
      text: 'More referrals',
      fit: '80%',
      fitWord: '80% sure',
      rangeWords: 'Somewhere between 8 and 14 files a month',
      howLikely: { word: 'POSSIBLE', text: 'Possible' },
      likelihood: '72% likely',
    });
    const sneaky = goal({ goalId: 'g_sneak', text: 'Fewer gaps', fit: 'FAIRLY_SURE', fitWord: 'about 7 in 10' });
    render(
      <NativeWorkspace
        initial={answer([puzzle, goals('PROPOSED', [figures, sneaky])])}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Set our goals/);

    expect(document.body.textContent).not.toMatch(/80|72|%|between 8 and 14|7 in 10/);
    expect(screen.queryByText('Possible')).not.toBeInTheDocument();
    expect(screen.getByText('Fairly sure')).toBeInTheDocument();
    expect(screen.getAllByText('How it looks to me')).toHaveLength(1);
  });

  it('shows the benchmark note once when the declaration cites one', () => {
    const note =
      'This is a starting point from similar businesses, and our own results may differ, so we will check it together.';
    const declared = declare(
      '0010',
      'OUR_GOALS',
      'GOALS',
      {
        stage: 'PROPOSED',
        goals: [goal(), goal({ goalId: 'g_two', text: 'Fewer gaps', benchmarkNote: note })],
        benchmarkNote: note,
      },
      { state: 'DRAFT' }
    );
    render(<NativeWorkspace initial={answer([puzzle, declared])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    expect(screen.getAllByText(note)).toHaveLength(1);
  });

  it('points at a goal from the keyboard, which attaches it to the next turn', () => {
    render(<NativeWorkspace initial={answer([puzzle, goals()])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    fireEvent.click(screen.getByRole('button', { name: /Goal: Close 12 files a month/ }));
    expect(currentPointTarget()).toMatchObject({ outputId: '0010', targetId: 'g_files' });
    expect(screen.getByText('Pointing at: Goal: Close 12 files a month')).toBeInTheDocument();
  });

  it('reads a GOALS declaration at stage CONFIRMED as "goals confirmed", from the declaration alone', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle, goals('CONFIRMED', [goal({ status: 'CONFIRMED' })])])}
        locale="en"
        relationshipId="r-1"
      />
    );

    expect(within(screen.getByRole('tab', { name: /Set our goals/ })).getByText('Confirmed')).toBeInTheDocument();
    openTab(/Set our goals/);
    expect(screen.getByText('Our goals are confirmed')).toBeInTheDocument();
    expect(screen.getAllByText('Confirmed').length).toBeGreaterThan(1);
  });

  it('shows the empty declaration with its own words and examples', () => {
    const empty = declare('0010', 'OUR_GOALS', 'GOALS', {
      stage: 'EMPTY',
      empty: {
        title: 'Tell me our goals',
        hint: 'In our own words, numbers if we have them.',
        examples: ['Close 12 files a month'],
      },
      goals: [],
    });
    render(<NativeWorkspace initial={answer([puzzle, empty])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);
    expect(screen.getByRole('heading', { name: 'Tell me our goals' })).toBeInTheDocument();
    expect(screen.getByText('“Close 12 files a month”')).toBeInTheDocument();
  });
});

describe('Our 90 days, the PLAN declaration (R029)', () => {
  it('draws a second agent plan as a proposal: the goal line, the tracks, what we need from us and the season in words, and no range or likelihood', () => {
    render(<NativeWorkspace initial={answer([puzzle, goals(), plan])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    const region = screen.getByRole('region', { name: 'Our 90 days' });
    expect(within(region).getByText('A proposal · nothing is locked')).toBeInTheDocument();
    expect(within(region).getByText('Close 12 files a month')).toBeInTheDocument();
    expect(within(region).getByText('Our filings')).toBeInTheDocument();
    expect(within(region).queryByText(/Somewhere between 8 and 14/)).not.toBeInTheDocument();
    expect(within(region).queryByText('How likely')).not.toBeInTheDocument();
    expect(
      within(region).queryByText('Our own words · A starting assumption for our kind of work')
    ).not.toBeInTheDocument();
    expect(within(region).getByText('January 2027')).toBeInTheDocument();
    expect(within(region).getByText('Month 2')).toBeInTheDocument();
    expect(within(region).getByText('Season is not known yet')).toBeInTheDocument();
    expect(within(region).getByText('What I need from us')).toBeInTheDocument();
    expect(within(region).getByText('The list of our open files')).toBeInTheDocument();
    expect(within(region).getByText(/This is a starting point from similar businesses/)).toBeInTheDocument();
    expect(within(region).queryByRole('slider')).not.toBeInTheDocument();
  });

  it('points at a track by its profile dimension, from the keyboard, and shows the track level and the once-said reason in words', () => {
    render(<NativeWorkspace initial={answer([puzzle, goals(), plan])} locale="en" relationshipId="r-1" />);
    openTab(/Set our goals/);

    expect(screen.getByRole('button', { name: /Our filings.*I act on this/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Our arbitration.*Not in our plan yet/ })).toBeInTheDocument();
    expect(screen.getByText(/I only watch and advise\. I will say this once\./)).toBeInTheDocument();
    const track = screen.getByRole('button', { name: /Track: Our notices/ });
    fireEvent.click(track);
    expect(currentPointTarget()).toMatchObject({ outputId: '0020', targetId: 'rp' });
    expect(screen.getByRole('button', { name: /Track: Our notices/ })).toHaveAttribute('aria-pressed', 'true');
    expect(document.body.textContent).not.toMatch(/TRACK_/);
  });

  it('names the pick from the pricing source, and the PLAN never reads as the goals view', () => {
    const packages = parsePackages({
      items: [{ packageCode: 'S1', displayName: 'Source smaller', priceInclGstPaise: 400000, components: [] }],
    });
    render(
      <NativeWorkspace initial={answer([puzzle, goals(), plan])} locale="en" packages={packages} relationshipId="r-1" />
    );
    openTab(/Set our goals/);
    const region = screen.getByRole('region', { name: 'Our 90 days' });
    expect(within(region).getByText('Source smaller')).toBeInTheDocument();
    expect(within(region).queryByText('Declared name')).not.toBeInTheDocument();
    expect(screen.getAllByRole('list', { name: 'Our goals' })).toHaveLength(1);
  });
});

describe('the profile in the Operation tab (R060, R024)', () => {
  it('draws the sphere, the leak, the signals from outside and inside, and takes package names and prices from the pricing source', () => {
    const packages = parsePackages({
      items: [
        { packageCode: 'S2', displayName: 'Source bigger', priceInclGstPaise: 900000, components: [] },
        { packageCode: 'S1', displayName: 'Source smaller', priceInclGstPaise: 400000, components: [] },
      ],
    });
    render(
      <NativeWorkspace
        initial={answer([puzzle, goals('CONFIRMED'), profile()], ready)}
        locale="en"
        packages={packages}
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);

    expect(screen.getByText('Our biggest leak looks like Our filings')).toBeInTheDocument();
    expect(screen.getByText('1–3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Our filings/ })).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('Where we leak')).toBeInTheDocument();
    expect(screen.getByText('Read from our public notices', { selector: '.nt-se' })).toBeInTheDocument();
    expect(screen.getByText('Needs a read-only connection')).toBeInTheDocument();
    expect(screen.getByText('Until then: anywhere on the scale')).toBeInTheDocument();
    expect(screen.getByText('Outside')).toBeInTheDocument();
    expect(screen.getByText('Inside')).toBeInTheDocument();

    expect(screen.getByRole('heading', { name: 'Our recommendation: Source smaller' })).toBeInTheDocument();
    expect(screen.queryByText('Declared name')).not.toBeInTheDocument();
    const list = document.querySelector('.nt-pks') as HTMLElement;
    expect(within(list).getByText(/4,000/)).toBeInTheDocument();
    expect(within(list).getByText('Fairly sure')).toBeInTheDocument();
    expect(within(list).getByText('Very sure')).toBeInTheDocument();
    expect(within(list).getByText('It covers every track we asked for')).toBeInTheDocument();
    expect(screen.queryByText('I can act on: Our filings')).not.toBeInTheDocument();
    expect(
      screen.getByText(/This is a starting point from similar businesses, and our own results may differ/)
    ).toBeInTheDocument();
    expect(screen.getByText(/The goal is ours and WAOOAW promises no number/)).toBeInTheDocument();
  });

  it('shows no price at all when the pricing source is silent', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle, goals('CONFIRMED'), profile()], ready)}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);
    expect(document.querySelector('.nt-pp')).toBeNull();
    expect(screen.getByRole('heading', { name: 'Our recommendation: Declared name' })).toBeInTheDocument();
  });

  it('points at a dimension, at one of its signals (by the dimension) and at a package card by pk_<code>', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle, goals('CONFIRMED'), profile()], ready)}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);

    fireEvent.click(screen.getByRole('button', { name: /Open notices/ }));
    expect(currentPointTarget()).toMatchObject({ outputId: '0030', targetId: 'fp' });
    fireEvent.click(screen.getByRole('button', { name: /Package: Declared name/ }));
    expect(currentPointTarget()).toMatchObject({ outputId: '0030', targetId: 'pk_S1' });
    expect(screen.getByRole('button', { name: /Package: Declared name/ })).toHaveAttribute('aria-pressed', 'true');
  });

  it('shows what is missing when the profile is NOT_READY, and asks for the yes when it is READY_TO_RUN, scoring nothing', () => {
    const missing = profile({
      state: 'NOT_READY',
      intro: 'I would rather score us once, fairly.',
      dimensions: [],
      requirements: [
        { key: 'profile.req.induction', text: 'Our basics confirmed and approved', met: true },
        { key: 'profile.req.goals', text: 'Our goals confirmed', met: false },
      ],
    });
    const { unmount } = render(
      <NativeWorkspace initial={answer([puzzle, missing], ready)} locale="en" relationshipId="r-1" />
    );
    openTab(/Run and improve/);
    expect(screen.getByText('Our basics confirmed and approved')).toBeInTheDocument();
    expect(screen.queryByText('Our level')).not.toBeInTheDocument();
    unmount();

    render(
      <NativeWorkspace
        initial={answer([puzzle, profile({ state: 'READY_TO_RUN', dimensions: [] })], ready)}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);
    expect(screen.getByRole('heading', { name: 'We have what we need' })).toBeInTheDocument();
    expect(screen.queryByText('Our level')).not.toBeInTheDocument();
  });

  it('shows a dimension with nothing read as not read yet, never as a rating', () => {
    render(
      <NativeWorkspace
        initial={answer(
          [
            puzzle,
            goals('CONFIRMED'),
            profile({
              dimensions: [dimension({ rating: null, ratingText: '', isLeak: false, signals: [] })],
              leak: null,
            }),
          ],
          ready
        )}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);
    expect(screen.getByText('Not read yet')).toBeInTheDocument();
  });

  it('keeps the tab closed until the server says READY, so no profile or preview shows', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle, profile(), preview], { goals: 'CONFIRMED', operations: 'LOCKED' })}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);

    expect(screen.getByText('Our profile opens when it has what it needs')).toBeInTheDocument();
    expect(screen.queryByText('Our filings')).not.toBeInTheDocument();
    expect(screen.queryByText('Preview · not published')).not.toBeInTheDocument();
  });

  it('draws the two meters in words and the honest limits when the declaration carries them', () => {
    render(
      <NativeWorkspace
        initial={answer(
          [
            puzzle,
            goals('CONFIRMED'),
            profile({
              meters: { knowing: { meter: 'SOME' }, likely: 'POSSIBLE' },
              limits: ['I cannot see our private diary yet'],
              question: 'How many hearings do we have each month?',
            }),
          ],
          ready
        )}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);

    const meters = screen.getByRole('list', { name: 'Two meters, in words' });
    expect(within(meters).getByText('Some')).toBeInTheDocument();
    expect(within(meters).getByText('Possible')).toBeInTheDocument();
    expect(meters.textContent).not.toMatch(/%/);
    expect(screen.getByText('I cannot see our private diary yet')).toBeInTheDocument();
    expect(document.querySelectorAll('.nt-bar i.on')).toHaveLength(2);
  });
});

describe('the first week, the PREVIEW declaration (R030)', () => {
  it('labels every entry and draft as a preview and offers nothing that publishes or sends', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle, goals('CONFIRMED'), profile(), preview], ready)}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);

    const region = screen.getByRole('region', { name: 'Our first week, as a preview' });
    expect(within(region).getByText('A preview only. Nothing is posted and nothing is used up.')).toBeInTheDocument();
    expect(within(region).getAllByText('Preview · not published').length).toBeGreaterThanOrEqual(3);
    expect(within(region).getByText('A short note about our hearing date.')).toBeInTheDocument();
    expect(within(region).getByText('Our quarter in files')).toBeInTheDocument();
    expect(within(region).getAllByText('Passed')).toHaveLength(2);
    expect(within(region).getByText('I learned: shorter notes suit us.')).toBeInTheDocument();
    expect(
      within(region).queryByRole('button', { name: /^(publish|send|approve|post|schedule)\b/i })
    ).not.toBeInTheDocument();
  });

  it('points at a draft by its itemId; a calendar day with no draft cannot be pointed at', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle, goals('CONFIRMED'), profile(), preview], ready)}
        locale="en"
        relationshipId="r-1"
      />
    );
    openTab(/Run and improve/);

    fireEvent.click(screen.getByRole('button', { name: 'Preview: Hearing note' }));
    expect(currentPointTarget()).toMatchObject({ outputId: '0040', targetId: 'pv_1' });
    expect(screen.getByRole('button', { name: 'Preview: Hearing note' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.queryByRole('button', { name: /Preview: Our quarter in files/ })).not.toBeInTheDocument();
  });

  it('falls back to the declaration words for a kind it cannot draw, never a broken card', () => {
    const odd = declare(
      '0050',
      'mystery',
      'HOLOGRAM',
      { x: 1 },
      {
        fallback: [{ type: 'TEXT', data: { text: 'I found three hearings on our notice board.' } }],
        title: { text: 'A thing' },
      }
    );
    const old = declare(
      '0051',
      'OUR_FIRST_WEEK_2',
      'PREVIEW',
      { week: [] },
      { kindVersion: 9, fallback: [{ type: 'TEXT', data: { text: 'Our week, in words.' } }] }
    );
    render(<NativeWorkspace initial={answer([puzzle, odd, old])} locale="en" relationshipId="r-1" />);

    expect(screen.getByRole('heading', { name: 'More from me' })).toBeInTheDocument();
    expect(screen.getByText('I found three hearings on our notice board.')).toBeInTheDocument();
    expect(screen.getByText('Our week, in words.')).toBeInTheDocument();
  });
});

describe('the trial rhythm, from trial-status (R031)', () => {
  it('shows the days left and the end date from the Business Platform, with a kind singular, and nothing when it is unreadable', () => {
    const { unmount } = render(
      <NativeWorkspace
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus() })}
      />
    );
    expect(screen.getByText(/Free trial · 4 days left · Ends (January 10, 2027|10 January 2027)/)).toBeInTheDocument();
    unmount();

    const { unmount: second } = render(
      <NativeWorkspace
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus({ daysLeft: 1 }) })}
      />
    );
    expect(screen.getByText(/Free trial · 1 day left/)).toBeInTheDocument();
    second();

    render(
      <NativeWorkspace
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus({ billingReadable: false, daysLeft: null, endsOn: null }) })}
      />
    );
    expect(screen.getByText('Free trial')).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/days left/);
  });

  it('shows nothing of the trial when the switch is off', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({
          status: { relationshipId: 'r-1', switchOn: false },
          story: { relationshipId: 'r-1', switchOn: false },
        })}
      />
    );
    expect(document.querySelector('.nt-trialchip')).toBeNull();
    expect(screen.queryByRole('link', { name: 'Continue to hire' })).not.toBeInTheDocument();
  });

  it('re-reads the trial status and story through the Next routes after a finished turn', async () => {
    const calls: string[] = [];
    global.fetch = jest.fn(async (url: string) => {
      calls.push(String(url));
      return { ok: false } as Response;
    }) as never;
    render(<NativeWorkspace initial={answer([puzzle])} locale="en" relationshipId="r-1" />);
    const { publishConversationActivity } = await import('@/lib/conversation-events');
    act(() => publishConversationActivity('done'));

    await waitFor(() => expect(calls.length).toBeGreaterThanOrEqual(3));
    expect(calls).toEqual(
      expect.arrayContaining([
        '/api/relationships/r-1/workspace/outputs',
        '/api/relationships/r-1/trial-status',
        '/api/relationships/r-1/trial-story',
      ])
    );
    expect(calls.some((url) => url.includes('hire-plan') || url.includes('hire-start'))).toBe(false);
  });
});

describe('what we did together, from trial-story (R032)', () => {
  it('shows only evidenced lines, what I would do next, the limits stated plainly, the sources, and one path to hire linked to this trial', () => {
    render(
      <NativeWorkspace
        hireDefaults={defaults}
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus(), story: trialStory() })}
      />
    );

    const region = screen.getByRole('group', { name: 'What we did together' });
    expect(
      within(region).getByText('I read our public notices and found three that need a reply.')
    ).toBeInTheDocument();
    expect(within(region).queryByText('A line with no evidence is not shown.')).not.toBeInTheDocument();
    expect(
      within(region).getByText('In our first month I would start with our filings and watch the rest.')
    ).toBeInTheDocument();
    expect(within(region).getByText('What I would and would not do at first')).toBeInTheDocument();
    expect(
      within(region).getByText('I will act on our filings and will not send anything without our yes')
    ).toBeInTheDocument();
    expect(within(region).getByText(/Court site · .*2027/)).toBeInTheDocument();
    const link = screen.getByRole('link', { name: 'Continue to hire' });
    expect(link).toHaveAttribute(
      'href',
      `/marketplace/legal-pro?professionalType=LEGAL_PRO&version=1.2.0&intent=hire&fromTrial=${TRIAL_ID}`
    );
    expect(screen.getAllByRole('link', { name: 'Continue to hire' })).toHaveLength(1);
    expect(screen.getByText('We can take our time. Our trial carries on until it ends.')).toBeInTheDocument();
  });

  it('shows no story when the server says it is not available yet', () => {
    render(
      <NativeWorkspace
        hireDefaults={defaults}
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus(), story: trialStory({ available: false, story: null, phase: '' }) })}
      />
    );
    expect(screen.queryByRole('group', { name: 'What we did together' })).not.toBeInTheDocument();
    // WC235-R008 (Founder-approved 31 Dec 2026): a live trial can be hired before its story exists, and the link carries the trial's own id.
    expect(screen.getByRole('link', { name: 'Continue to hire' })).toHaveAttribute(
      'href',
      expect.stringContaining('intent=hire&fromTrial=')
    );
  });

  it("says the server's own plain words, and offers no link, when the hire step is not offered", () => {
    const closed = hireStep({
      offered: false,
      reason: 'HIRING_NOT_OPEN',
      plainMessage: 'Hiring is not open yet. Nothing is charged.',
    });
    render(
      <NativeWorkspace
        hireDefaults={defaults}
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus({ hireStep: closed }), story: trialStory({ hireStep: closed }) })}
      />
    );
    expect(screen.getByText('Hiring is not open yet. Nothing is charged.')).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Continue to hire' })).not.toBeInTheDocument();
  });

  it('shows nothing about hiring for a trial that is already hired', () => {
    const hired = hireStep({ offered: false, reason: 'ALREADY_HIRED' });
    render(
      <NativeWorkspace
        hireDefaults={defaults}
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus({ hireStep: hired }), story: trialStory({ hireStep: hired }) })}
      />
    );
    expect(screen.queryByRole('group', { name: 'What we did together' })).not.toBeInTheDocument();
  });

  it('builds the hire path only from the delivered patterns, never from a link in an answer', () => {
    const odd = hireStep({ href: 'https://evil.example/pay' });
    const { unmount } = render(
      <NativeWorkspace
        hireDefaults={{ ...defaults, slug: '../admin' }}
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus({ hireStep: odd }), story: trialStory({ hireStep: odd }) })}
      />
    );
    expect(screen.queryByRole('link', { name: 'Continue to hire' })).not.toBeInTheDocument();
    expect(document.body.innerHTML).not.toContain('evil.example');
    unmount();
    render(
      <NativeWorkspace
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus({ hireStep: odd }), story: trialStory({ hireStep: odd }) })}
      />
    );
    expect(screen.queryByRole('link', { name: 'Continue to hire' })).not.toBeInTheDocument();
  });
});

describe('the kind end of a trial with no hire (R035)', () => {
  const retention = {
    retainUntil: '2027-04-10T00:00:00Z',
    retentionDays: 90,
    state: 'KEPT',
    canReturn: true,
    offerApplies: true,
    plainMessage: 'The payment is confirmed on or before the trial end, so the offer applies.',
  };
  const ended = (extra: Record<string, unknown> = {}) =>
    trialStatus({ status: 'EXPIRED', daysLeft: 0, retention, ...extra });

  it('ends kindly with no charge, the retention date, the way back and the offer as billing states it', () => {
    render(
      <NativeWorkspace
        hireDefaults={defaults}
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: ended(), story: trialStory({ phase: 'END' }) })}
      />
    );

    expect(screen.getByText('Free trial · Ended')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Our trial has ended' })).toBeInTheDocument();
    expect(screen.getByText(/Nothing was charged and nothing is committed/)).toBeInTheDocument();
    expect(screen.getByText(/until (April 10, 2027|10 April 2027)/)).toBeInTheDocument();
    expect(
      screen.getByText(/We can come back and hire me before then, and nothing we did is lost/)
    ).toBeInTheDocument();
    expect(screen.getByText(/the offer applies/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Continue to hire' })).toBeInTheDocument();
    expect(screen.queryByText(/hurry|last chance|only \d|limited|expires/i)).not.toBeInTheDocument();
  });

  it('does not offer the way back once the server says the owner cannot return', () => {
    const gone = hireStep({
      offered: false,
      reason: 'RETENTION_ENDED',
      plainMessage: 'Our trial ended a while ago and what we prepared is no longer kept.',
    });
    render(
      <NativeWorkspace
        hireDefaults={defaults}
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({
          status: ended({ hireStep: gone, retention: { ...retention, canReturn: false, offerApplies: false } }),
        })}
      />
    );
    expect(screen.queryByText(/We can come back and hire me/)).not.toBeInTheDocument();
    expect(screen.getByText('Our trial ended a while ago and what we prepared is no longer kept.')).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Continue to hire' })).not.toBeInTheDocument();
  });

  it('still ends kindly when no retention date was sent', () => {
    render(
      <NativeWorkspace
        hireDefaults={defaults}
        initial={answer([puzzle])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: ended({ retention: null }) })}
      />
    );
    expect(screen.getByText(/I will tell us the date before I erase them/)).toBeInTheDocument();
  });
});

describe('the hire: its start date and "Approve our 90 days" (R033, R034)', () => {
  const hiredOutputs = (tabs: Record<string, string> = {}) =>
    answer([puzzle, goals(), plan], { operations: 'LOCKED', ...tabs });

  it('says the hire start date as billing recorded it, discloses the offer exactly, and says so when the time came from our own clock', () => {
    const { unmount } = render(
      <NativeWorkspace
        hired
        initial={hiredOutputs()}
        locale="en"
        relationshipId="r-9"
        trial={facts({ hireStart: hireStart() })}
      />
    );
    expect(screen.getByText(/Our hire started on (January 12, 2027|12 January 2027)\./)).toBeInTheDocument();
    expect(screen.getByText(/the payment is confirmed on or before the trial end/)).toBeInTheDocument();
    expect(screen.getByText(/This applies to us\./)).toBeInTheDocument();
    expect(screen.queryByText(/our own clock/)).not.toBeInTheDocument();
    unmount();

    render(
      <NativeWorkspace
        hired
        initial={hiredOutputs()}
        locale="en"
        relationshipId="r-9"
        trial={facts({ hireStart: hireStart({ source: 'SERVER_FALLBACK' }) })}
      />
    );
    expect(screen.getByText(/our own clock/)).toBeInTheDocument();
  });

  it('turns the plan into "Approve our 90 days", waiting for the confirmation turn, with no other way to approve', () => {
    render(
      <NativeWorkspace
        hired
        initial={hiredOutputs()}
        locale="en"
        relationshipId="r-9"
        trial={facts({ hireStart: hireStart(), hirePlan: hirePlan() })}
      />
    );

    expect(
      screen.getByText('Our hire has started. Next, we approve our 90 days together, in the conversation.')
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole('tab', { name: /Set our goals/ })).getByText('Approve our 90 days')
    ).toBeInTheDocument();
    openTab(/Set our goals/);
    const region = screen.getByRole('region', { name: 'Approve our 90 days' });
    expect(within(region).getByText(/To approve it, we say so in the conversation/)).toBeInTheDocument();
    expect(within(region).getAllByRole('button', { name: /confirm/i })).toHaveLength(1);
  });

  it('sends the confirmation as a conversation turn naming the plan digest, then asks the Business Platform, and says what happened', async () => {
    const requests: string[] = [];
    const stop = subscribeTurnRequest((request) => requests.push(request.text));
    global.fetch = jest.fn(async (url: string, init?: RequestInit) =>
      String(url).endsWith('/hire-plan/confirm')
        ? ({
            ok: true,
            status: 200,
            json: async () => ({
              relationshipId: 'r-9',
              result: { outcome: 'CONFIRMED', confirmed: true, plainMessage: 'Confirmed.' },
            }),
            init,
          } as unknown as Response)
        : ({ ok: false } as Response)
    ) as never;
    render(
      <NativeWorkspace
        hired
        initial={hiredOutputs()}
        locale="en"
        relationshipId="r-9"
        trial={facts({ hirePlan: hirePlan() })}
      />
    );
    openTab(/Set our goals/);

    fireEvent.click(screen.getByRole('button', { name: 'Confirm our 90 days' }));

    await waitFor(() =>
      expect(screen.getByText('Our 90 days are confirmed. Our operation workspace opens next.')).toBeInTheDocument()
    );
    expect(requests).toEqual(['We confirm our 90 days. Plan reference sha256:abcdef0123456789abcdef.']);
    const post = jest.mocked(global.fetch).mock.calls.find(([url]) => String(url).endsWith('/hire-plan/confirm'));
    expect(post?.[1]).toMatchObject({ method: 'POST' });
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({
      planDigest: 'sha256:abcdef0123456789abcdef',
      confirmation: 'CONFIRM_PLAN',
    });
    stop();
  });

  it.each([
    ['PAYMENT_NOT_CONFIRMED_YET', 409, 'Our payment is not confirmed yet. We can confirm as soon as it is.'],
    ['NO_PROPOSED_GOAL', 409, 'There is no proposed goal to confirm yet.'],
    ['CONFIRMATION_INVALID', 409, 'That confirmation was not accepted. Nothing changed.'],
    ['PLAN_DIGEST_MISMATCH', 409, 'The plan changed since we read it. Let us read it again, then confirm.'],
  ])('says plainly what happened when the confirmation is refused with %s', async (outcome, status, words) => {
    global.fetch = jest.fn(async (url: string) =>
      String(url).endsWith('/hire-plan/confirm')
        ? ({ ok: false, status, json: async () => ({ result: { outcome } }) } as unknown as Response)
        : ({ ok: false } as Response)
    ) as never;
    render(
      <NativeWorkspace
        hired
        initial={hiredOutputs()}
        locale="en"
        relationshipId="r-9"
        trial={facts({ hirePlan: hirePlan() })}
      />
    );
    openTab(/Set our goals/);
    fireEvent.click(screen.getByRole('button', { name: 'Confirm our 90 days' }));
    await waitFor(() => expect(screen.getByText(words)).toBeInTheDocument());
    expect(screen.getByRole('button', { name: 'Confirm our 90 days' })).toBeEnabled();
  });

  it("offers no confirmation until the server says the plan is ready, and says the server's words instead", () => {
    render(
      <NativeWorkspace
        hired
        initial={hiredOutputs()}
        locale="en"
        relationshipId="r-9"
        trial={facts({
          hirePlan: hirePlan({ readyToConfirm: false, plainMessage: 'Our payment is not confirmed yet.' }),
        })}
      />
    );
    openTab(/Set our goals/);
    expect(screen.queryByRole('button', { name: 'Confirm our 90 days' })).not.toBeInTheDocument();
    expect(screen.getByText('Our payment is not confirmed yet.')).toBeInTheDocument();
  });

  it('shows the plan as confirmed, and no confirmation, once the plan is confirmed; and the operation workspace link when Operation is ready', () => {
    render(
      <NativeWorkspace
        hired
        initial={answer([puzzle, goals('CONFIRMED'), plan], { goals: 'CONFIRMED', operations: 'READY' })}
        locale="en"
        relationshipId="r-9"
        trial={facts({ hirePlan: hirePlan({ confirmed: true }) })}
      />
    );
    openTab(/Set our goals/);
    expect(screen.getByText('Confirmed by us')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Confirm our 90 days' })).not.toBeInTheDocument();
    expect(
      screen.queryByText('Our hire has started. Next, we approve our 90 days together, in the conversation.')
    ).not.toBeInTheDocument();
    openTab(/Run and improve/);
    expect(screen.getByRole('link', { name: 'Open our operation workspace' })).toHaveAttribute(
      'href',
      '/relationships/r-9'
    );
  });

  it('re-reads the hire start and the plan, not the trial, after a finished turn', async () => {
    const calls: string[] = [];
    global.fetch = jest.fn(async (url: string) => {
      calls.push(String(url));
      return { ok: false } as Response;
    }) as never;
    render(<NativeWorkspace hired initial={hiredOutputs()} locale="en" relationshipId="r-9" />);
    const { publishConversationActivity } = await import('@/lib/conversation-events');
    act(() => publishConversationActivity('done'));
    await waitFor(() => expect(calls).toContain('/api/relationships/r-9/hire-plan'));
    expect(calls).toContain('/api/relationships/r-9/hire-start');
    expect(calls.some((url) => url.includes('trial-status') || url.includes('trial-story'))).toBe(false);
  });
});

describe('the tab the customer is on rides with each turn (R060)', () => {
  it('tells the dock which tab is open, and nothing once the page is left', () => {
    const { unmount } = render(
      <NativeWorkspace initial={answer([puzzle, goals()])} locale="en" relationshipId="r-1" />
    );
    expect(currentActiveTab()).toBe('INDUCT');
    openTab(/Set our goals/);
    expect(currentActiveTab()).toBe('GOALS');
    openTab(/Run and improve/);
    expect(currentActiveTab()).toBe('OPERATIONS');
    unmount();
    expect(currentActiveTab()).toBeNull();
  });
});

describe('languages and the voice', () => {
  it('has every trial word in Hindi and Marathi, as the English has them', () => {
    const english = Object.keys(trialCopyCatalogues.en ?? {});
    expect(english.length).toBeGreaterThanOrEqual(100);
    for (const language of ['hi', 'mr'] as const) {
      const catalogue = trialCopyCatalogues[language] as Record<string, string>;
      expect(Object.keys(catalogue)).toEqual(english);
      for (const key of [
        'planTitle',
        'planProposal',
        'previewBadge',
        'endedTitle',
        'hireStep',
        'goalNotEnough',
        'meterKnowing2',
        'confirmPlanButton',
        'confirmDone',
        'hireStartedOn',
      ])
        expect(catalogue[key]).not.toBe((trialCopyCatalogues.en as Record<string, string>)[key]);
    }
  });

  it('draws the plan, the end and the confirmation in Hindi and Marathi without English headings', () => {
    for (const locale of ['hi', 'mr']) {
      const copy = nativeCopy(locale);
      const { unmount } = render(
        <NativeWorkspace
          hired
          initial={answer([puzzle, goals(), plan])}
          locale={locale}
          relationshipId="r-9"
          trial={facts({ hirePlan: hirePlan(), hireStart: hireStart() })}
        />
      );
      openTab(new RegExp(copy.tabGoals));
      expect(screen.getByRole('heading', { name: copy.planApproveTitle })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: copy.confirmPlanButton })).toBeInTheDocument();
      expect(screen.queryByText('Approve our 90 days')).not.toBeInTheDocument();
      expect(screen.queryByText('Confirm our 90 days')).not.toBeInTheDocument();
      unmount();
    }
  });

  it('has the judged-goal words in Hindi and Marathi, with the same placeholders, and no figure written into any of them', () => {
    const keys = [
      'wordTakingShape',
      'goalFit',
      'goalNotEnough',
      'goalQuestion',
      'goalWhy',
      'goalSource',
      'pointReason',
      'goalSeen',
      'goalSeenNone',
      'goalAssume',
      'goalAssumeHint',
      'pointAssumption',
      'goalChange',
      'goalNeed',
      'leverPackageUnits',
      'leverTime',
      'leverConnection',
      'leverFact',
      'goalStart',
      'goalStepDefault',
      'goalQuestionPoint',
      'goalQuestionAt',
      'goalQuestionTalk',
      'goalQuestionSkip',
    ];
    const placeholders = (value: string) => (value.match(/\{\w+\}/g) ?? []).sort();
    const english = trialCopyCatalogues.en as Record<string, string>;
    for (const language of ['hi', 'mr'] as const) {
      const catalogue = trialCopyCatalogues[language] as Record<string, string>;
      for (const key of keys) {
        expect(catalogue[key]).toBeTruthy();
        expect(catalogue[key]).not.toBe(english[key]);
        expect(placeholders(catalogue[key])).toEqual(placeholders(english[key]));
      }
    }
    for (const catalogue of Object.values(trialCopyCatalogues)) {
      for (const key of keys) expect((catalogue as Record<string, string>)[key]).not.toMatch(/\d/);
    }
    for (const locale of ['en', 'hi', 'mr']) {
      const copy = nativeCopy(locale) as Record<string, string>;
      for (const value of Object.values(copy)) expect(value).not.toMatch(/\d+\s*%/);
    }
  });

  it('draws a judged goal and a goal that is still taking shape in Hindi and Marathi, without English headings', () => {
    const thin = goal({
      goalId: 'g_thin',
      text: 'More referrals',
      fit: 'NOT_ENOUGH_TO_SAY',
      fitWord: '',
      firstSteps: [],
      question: { pieceId: null, text: 'q?', reasonKey: 'k', skippable: true },
    });
    for (const locale of ['hi', 'mr']) {
      const copy = nativeCopy(locale);
      const { unmount } = render(
        <NativeWorkspace
          initial={answer([puzzle, goals('PROPOSED', [goal(), thin])])}
          locale={locale}
          relationshipId="r-1"
        />
      );
      openTab(new RegExp(copy.tabGoals));
      for (const heading of [copy.goalWhy, copy.goalAssume, copy.goalChange, copy.goalStart, copy.goalSeen])
        expect(screen.getAllByRole('heading', { name: heading }).length).toBeGreaterThan(0);
      expect(screen.getByText(copy.wordTakingShape)).toBeInTheDocument();
      expect(screen.getByText(copy.goalStepDefault)).toBeInTheDocument();
      expect(
        screen.getAllByRole('button', {
          name: fillCopy(copy.pointAssumption, { assumption: 'Two of us handle every file' }),
        }).length
      ).toBeGreaterThan(0);
      for (const english of [
        'Why I think so',
        'What I am assuming',
        'What would change it',
        'Where we start',
        'What I can already see',
      ])
        expect(screen.queryByText(english)).not.toBeInTheDocument();
      unmount();
    }
  });

  it('writes no urgency, scarcity, loss or countdown wording in any language, and never speaks to "you"', () => {
    const banned =
      /\b(hurry|last chance|act now|limited (time|offer)|don't miss|running out|expires? (in|soon)|only \d+ left|countdown|before it's too late)\b/i;
    for (const catalogue of Object.values(trialCopyCatalogues)) {
      for (const value of Object.values(catalogue as Record<string, string>)) expect(value).not.toMatch(banned);
    }
    for (const value of Object.values(trialCopyCatalogues.en as Record<string, string>))
      expect(value).not.toMatch(/\b(you|your|yours)\b/i);
  });
});

describe('reduced motion', () => {
  it('draws the same state at once: no flying and no animated class', () => {
    render(
      <NativeWorkspace
        initial={answer([puzzle, goals(), plan])}
        locale="en"
        relationshipId="r-1"
        trial={facts({ status: trialStatus(), story: trialStory() })}
      />
    );
    openTab(/Set our goals/);
    expect(document.querySelector('.nt-card, .fly, .snap')).toBeNull();
    expect(document.querySelector('.nt-goal [class*="anim"], .nt-goal [style*="transition"]')).toBeNull();
    expect(screen.getByRole('region', { name: 'Our 90 days' })).toBeInTheDocument();
  });
});
