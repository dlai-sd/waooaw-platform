// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R010, R012, R013, R014
// Constitutional basis: C-001, C-002, C-042, C-063
import { item, layers } from '@/components/operation/operation-test-data';
import {
  checkGoals,
  checkPost,
  checkPresence,
  presenceWord,
  checkProfile,
  checkTheme,
  diffEvents,
  eventLine,
  eventsText,
  fieldLine,
  goalsText,
  parseEvents,
  parseGoals,
  parseProfile,
  parseTitled,
  profileLine,
  proseOf,
  setFieldLine,
  sourceWord,
  titledText,
  trustMark,
  trustOf,
} from './grammar';

const withLayers = layers().map((layer) => ({ ...layer, on: true }));

describe('trust marks come from fields the platform already holds', () => {
  it('marks a customer event as mine, a computed layer as computed, two sources as verified and one as check', () => {
    expect(trustOf(item({ origin: 'CUSTOMER', authorState: 'CUSTOMER_OWNED' }))).toBe('mine');
    expect(trustOf(item({ layer: 'SEASON' }))).toBe('computed');
    expect(trustOf(item({ payload: { sources: ['a', 'b'] } }))).toBe('verified');
    expect(trustOf(item({ sourceRef: 'https://example.org/one' }))).toBe('check');
    expect(['verified', 'check', 'computed', 'mine'].map((trust) => trustMark(trust as never))).toEqual([
      '✓',
      '?',
      '◐',
      '★',
    ]);
  });

  it('writes the source in the words the page grammar reads back', () => {
    expect(sourceWord(item({ payload: { sources: ['a', 'b', 'c'] } }))).toBe('3 sources');
    expect(sourceWord(item())).toBe('1 source');
    expect(sourceWord(item({ origin: 'CUSTOMER' }))).toBe('mine');
  });
});

describe('events.md', () => {
  it('reads an event as one line and the line back as the same event', () => {
    const event = item({ startDate: '2026-12-11', endDate: '2026-12-13', title: 'Pune music festival' });
    const line = eventLine(event, withLayers);
    expect(line).toBe('11-13 Dec | Festivals | Pune music festival | 1 source');
    const { rows, check } = parseEvents(eventsText([event], withLayers, 12), 2026, 12, withLayers);
    expect(check.errors).toEqual([]);
    expect(rows).toEqual([
      {
        startDate: '2026-12-11',
        endDate: '2026-12-13',
        layerLabel: 'Festivals',
        name: 'Pune music festival',
        source: '1 source',
      },
    ]);
    expect(check.warns).toContain('Pune music festival has one source only. Please check the date.');
  });

  it('explains what is wrong in plain words and reports every bad line', () => {
    const text = [
      '30 Feb | Festivals | Bad | mine',
      '5 Dec | Unknown | Nope | mine',
      '6 Dec | Festivals | Odd | maybe',
      'no dates here',
    ].join('\n');
    const { check } = parseEvents(text, 2026, 12, withLayers);
    expect(check.errors).toHaveLength(4);
    expect(check.errors.join(' ')).toMatch(/different month|inside the month/);
    expect(check.errors.join(' ')).toMatch(/not one of your layers/);
    expect(check.errors.join(' ')).toMatch(/write the source as/);
    expect(check.errors.join(' ')).toMatch(/date \| layer \| name \| source/);
  });

  it('warns that a sensitive layer always needs approval', () => {
    const { check } = parseEvents('9 Dec | Religion | Some day | 2 sources', 2026, 12, withLayers);
    expect(check.errors).toEqual([]);
    expect(check.warns.join(' ')).toMatch(/sensitive layer/);
  });

  it('hides a removed line, adds a new one as the customer own, and never edits an agent event in place', () => {
    const kept = item({ itemId: 'a', title: 'Christmas', startDate: '2026-12-25', endDate: '2026-12-25' });
    const removed = item({ itemId: 'b', title: 'Old fair', startDate: '2026-12-02', endDate: '2026-12-02' });
    const { rows } = parseEvents(
      ['25 Dec | Festivals | Christmas | 2 sources', '14 Dec | Festivals | Free camp | mine'].join('\n'),
      2026,
      12,
      withLayers
    );
    const diff = diffEvents([kept, removed], rows);
    expect(diff.keep.map((entry) => entry.itemId)).toEqual(['a']);
    expect(diff.hide.map((entry) => entry.itemId)).toEqual(['b']);
    expect(diff.create.map((row) => row.name)).toEqual(['Free camp']);
  });
});

describe('theme and post pages', () => {
  it('splits a titled page into title and body and joins them again', () => {
    expect(parseTitled('Title: Smile\nOutcome: 40 patients\nA sentence.')).toEqual({
      title: 'Smile',
      body: 'Outcome: 40 patients\nA sentence.',
    });
    expect(titledText('Smile', 'Body.')).toBe('Title: Smile\nBody.');
    expect(parseTitled('no title').title).toBe('');
  });

  it('reads and sets one field line without touching the prose', () => {
    const body = 'Outcome: 40 new patients\nWinter is here. Festive plans are coming.';
    expect(fieldLine(body, 'Outcome')).toBe('40 new patients');
    expect(setFieldLine(body, 'Outcome', '50 patients')).toContain('Outcome: 50 patients');
    expect(setFieldLine('Some prose.', 'Goal', 'Reach 500')).toBe('Goal: Reach 500\nSome prose.');
    expect(proseOf(body)).toBe('Winter is here. Festive plans are coming.');
  });

  it('needs a title, two to five sentences and, by level, an outcome with a number or a goal line', () => {
    const month = 'Title: Smile\nOutcome: 40 new patients\nWinter is here. Festive plans are coming. Book a check-up.';
    expect(checkTheme(month, 'month').errors).toEqual([]);
    expect(checkTheme('Title: Smile\nOutcome: more patients\nOne sentence only.', 'month').errors).toHaveLength(2);
    expect(checkTheme('Winter. Festive.', 'week').errors.join(' ')).toMatch(/Title/);
    expect(checkTheme('Title: Week\nGoal: Reach 500\nFirst idea. Second idea.', 'week').errors).toEqual([]);
    expect(checkTheme('Title: Week\nFirst idea. Second idea.', 'week').errors.join(' ')).toMatch(/Goal/);
  });

  it('refuses promises of results in health posts and over-long captions', () => {
    expect(checkPost('Title: Tip\nBrush gently twice a day.').errors).toEqual([]);
    expect(checkPost('Title: Tip\nPainless and guaranteed!').errors.join(' ')).toMatch(/promise results/);
    expect(checkPost(`Title: Long\n${'a'.repeat(2300)}`).errors.join(' ')).toMatch(/Too long/);
    expect(checkPost('Title: Empty\n').errors.join(' ')).toMatch(/no text/);
  });
});

describe('goals.md compiles the theme pages', () => {
  it('lists the month outcome and activity and every week goal, and reads them back', () => {
    const text = goalsText('Outcome: 40 new patients\nActivity: three posts a week', [
      'Goal: Reach 500',
      'Goal: 20 bookings',
    ]);
    expect(text).toBe(
      'Month outcome: 40 new patients\nMonth activity: three posts a week\nWeek 1: Reach 500\nWeek 2: 20 bookings'
    );
    const goals = parseGoals(text);
    expect(goals.outcome).toBe('40 new patients');
    expect(goals.weeks.get(2)).toBe('20 bookings');
  });

  it('wants a number in the outcome and a goal for every week', () => {
    expect(checkGoals('Month outcome: more\nWeek 1: Reach 500', 2).errors).toHaveLength(2);
    expect(checkGoals('Month outcome: 40 patients\nMonth activity: daily\nWeek 1: a\nWeek 2: b', 2).errors).toEqual([]);
  });
});

describe('profile pages', () => {
  it('writes one line per thing understood with its state and reads corrections back', () => {
    const line = profileLine({ text: 'Family dental clinic', confirmed: false });
    expect(line).toBe('Family dental clinic | to confirm');
    expect(parseProfile('Family dental clinic | confirmed').rows).toEqual([
      { text: 'Family dental clinic', confirmed: true },
    ]);
    expect(parseProfile('broken line').check.errors).toHaveLength(1);
  });

  it('keeps the same number of lines and says what to do when nothing was proposed yet', () => {
    expect(checkProfile('a | confirmed\nb | confirmed', 2).errors).toEqual([]);
    expect(checkProfile('a | confirmed', 2).errors.join(' ')).toMatch(/one line for each/);
    expect(checkProfile('', 0).errors.join(' ')).toMatch(/nothing for this item yet/);
  });

  it('needs an answer for every platform', () => {
    expect(checkPresence('Facebook | present\nInstagram | not present', ['Facebook', 'Instagram']).errors).toEqual([]);
    expect(checkPresence('Facebook | present', ['Facebook', 'Instagram']).errors).toEqual([
      'Instagram needs an answer.',
    ]);
    expect(checkPresence('Facebook | maybe\nTikTok | present', ['Facebook']).errors).toHaveLength(2);
  });

  it('reads a present answer on a platform that cannot be connected yet as present, not as unanswered', () => {
    expect(presenceWord('NOT_YET_CONNECTABLE')).toBe('present');
    expect(presenceWord('UNANSWERED')).toBe('not answered');
  });
});
