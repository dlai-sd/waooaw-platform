// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R031, WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import { cardInsightsOf, cardLiveLineOf, cardStagesOf, cardTrialOf } from './card-data';
import { nativeCopy } from './copy';
import type { TrialStatus } from './trial';

const copy = nativeCopy('en');
const declaration = (componentKind: string, data: Record<string, unknown>) =>
  ({ outputId: '1', componentId: componentKind, componentKind, kindVersion: 1, data }) as never;
const piece = (pieceId: string, categoryId: string, state: string, value = '', basis: string | null = null) => ({
  pieceId,
  categoryId,
  label: `Label ${pieceId}`,
  needed: true,
  weight: 1,
  state,
  value,
  basis,
  sourceLine: '',
});
const puzzle = declaration('PUZZLE', {
  phase: 'OPEN',
  categories: [
    { categoryId: 'a', label: 'First', optional: false, hueIndex: 1 },
    { categoryId: 'b', label: 'Second', optional: false, hueIndex: 2 },
  ],
  pieces: [
    piece('p1', 'a', 'CONFIRMED', 'Yes'),
    piece('p2', 'a', 'SEEN', '62 reviews'),
    piece('p3', 'b', 'CHECK', '@ours', 'I only work with accounts we confirm.'),
  ],
  links: [],
  progress: { inPlace: 1, total: 3, neededDone: 3, neededOf: 5 },
  recent: { landed: [], found: ['p2'], completed: [] },
});

const status = (over: Partial<TrialStatus>): TrialStatus => ({
  trialId: 't',
  status: 'ACTIVE',
  billingReadable: true,
  startedAt: '2026-12-14T00:00:00Z',
  endsAt: '2026-12-28T00:00:00Z',
  endsOn: '2026-12-28',
  daysLeft: 11,
  hireStep: { offered: false, reason: '', plainMessage: '', fromTrialId: '' },
  retention: null,
  ...over,
});

describe('the trial on the card', () => {
  it('reads the length from the two dates billing gave and the day from the days left', () => {
    expect(cardTrialOf(status({}))).toEqual({
      daysLeft: 11,
      endsOn: '2026-12-28',
      startedOn: '2026-12-14T00:00:00Z',
      day: 4,
      days: 14,
    });
  });

  it('says nothing about the day when the dates are not both there, and nothing at all when billing is not readable', () => {
    expect(cardTrialOf(status({ startedAt: '' }))).toEqual({ daysLeft: 11, endsOn: '2026-12-28' });
    expect(cardTrialOf(status({ billingReadable: false }))).toBeUndefined();
    expect(cardTrialOf(null)).toBeUndefined();
  });
});

describe('the stages on the card', () => {
  it('are the profile dimensions, a figure only for one that is rated', () => {
    const profile = declaration('PROFILE', {
      dimensions: [
        {
          dimensionId: 'fp',
          name: 'Footprint',
          tool: 'Presence',
          rating: { low: 2, high: 2, words: 'Patchy' },
          ratingText: 'Patchy',
          evidenceCounts: { outside: 4, inside: 0, connected: 0 },
          signals: [],
        },
        { dimensionId: 'lg', name: 'Leads', rating: null, signals: [] },
      ],
    });
    expect(cardStagesOf([puzzle, profile], copy)).toEqual([
      { name: 'Footprint', detail: 'Presence', metric: { value: 'Patchy', note: '4 seen from outside' } },
      { name: 'Leads', detail: undefined, status: copy.hintNotStarted },
    ]);
  });

  it('are the puzzle categories before a profile exists, saying honestly how far each is', () => {
    expect(cardStagesOf([puzzle], copy)).toEqual([
      { name: 'First', status: '1 of 2 pieces are in place' },
      { name: 'Second', status: copy.hintNotStarted },
    ]);
    expect(cardStagesOf([], copy)).toEqual([]);
  });
});

describe('the panels on the card', () => {
  it('read what I noticed, what to check and the basics counted from the puzzle', () => {
    expect(cardInsightsOf([puzzle])).toEqual({
      noticed: { text: 'Label p2: 62 reviews', source: undefined },
      question: { text: 'Label p3: @ours', why: 'I only work with accounts we confirm.' },
      knowing: { done: 3, of: 5 },
    });
    expect(cardInsightsOf([])).toEqual({});
  });

  it('name the source being read now in the strip under the sphere, and nothing when none is', () => {
    const reading = [{ sourceId: 's', label: 'Our website', state: 'READING' as const, asOf: '' }];
    expect(cardLiveLineOf(reading, copy, 'en')).toContain('Our website');
    expect(cardLiveLineOf([{ ...reading[0], state: 'READ' }], copy, 'en')).toBeUndefined();
    expect(cardLiveLineOf(undefined, copy, 'en')).toBeUndefined();
  });
});
