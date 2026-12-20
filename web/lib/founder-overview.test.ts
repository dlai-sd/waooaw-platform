// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-05, S-04
// Constitutional basis: C-023, C-049, C-059, C-063

import type { FounderAlert } from '@/lib/api/founder';
import {
  type FounderOverview,
  countRecentSwitchChanges,
  founderAlertLines,
  overviewCards,
  readAlertCounts,
  readOperationsCounts,
  readPendingRequests,
} from './founder-overview';

const alert = (overrides: Partial<FounderAlert>): FounderAlert => ({
  code: 'A1',
  kind: 'PAYMENT_FAILED',
  eventKey: 'k',
  summary: 's',
  actionPath: '/admin/sales',
  occurredAt: null,
  raisedAt: '2026-12-01T00:00:00Z',
  newlyRaised: false,
  acknowledged: false,
  ...overrides,
});

const everything: FounderOverview = {
  staffRequests: 2,
  operations: { openSignals: 461, blockedMessages: 101, unresolvedMessages: 0 },
  moneyAlerts: 1,
  pricingWaiting: 3,
  trials: { kind: 'switch-off' },
  switchesChanged: 4,
};

describe('what the Founder overview reads', () => {
  it('counts the staff requests waiting, and says it could not read them when the answer is not a list', () => {
    expect(readPendingRequests({ requests: [{}, {}] })).toBe(2);
    expect(readPendingRequests({ requests: [] })).toBe(0);
    expect(readPendingRequests({ nope: true })).toBeNull();
    expect(readPendingRequests(null)).toBeNull();
  });

  it('reads the operations counts and refuses an answer that is not the overview', () => {
    expect(readOperationsCounts({ openSignals: 461, blockedMessages: 101, unresolvedMessages: 0 })).toEqual({
      openSignals: 461,
      blockedMessages: 101,
      unresolvedMessages: 0,
    });
    expect(readOperationsCounts({ environment: 'demo' })).toBeNull();
    expect(readOperationsCounts('x')).toBeNull();
  });

  it('counts money alerts that are open and pricing versions waiting, apart', () => {
    const counts = readAlertCounts([
      alert({ code: 'a' }),
      alert({ code: 'b', acknowledged: true }),
      alert({ code: 'c', kind: 'PRICING_AWAITING_AUTHORIZATION' }),
      alert({ code: 'd', kind: 'REFUND_REQUESTED' }),
    ]);
    expect(counts).toEqual({ moneyAlerts: 2, pricingWaiting: 1 });
    expect(readAlertCounts(null)).toEqual({ moneyAlerts: null, pricingWaiting: null });
  });

  it('counts the switches the Founder changed in the last week, and nothing the settings still hold', () => {
    const now = new Date('2026-12-20T00:00:00Z');
    const entry = (key: string, source: string, changedAt: string | null) => ({
      key,
      effectiveValue: 'true',
      source,
      changedAt,
    });
    const payload = {
      environment: 'demo',
      switches: [
        entry('a', 'runtime', '2026-12-19T00:00:00Z'),
        entry('b', 'runtime', '2026-12-01T00:00:00Z'),
        entry('c', 'settings', null),
        entry('d', 'runtime', 'not a date'),
      ],
    };
    expect(countRecentSwitchChanges(payload, now)).toBe(1);
    expect(countRecentSwitchChanges({ nope: true }, now)).toBeNull();
  });
});

describe('the overview cards', () => {
  it('give each card a count, one sentence and a link, in the order of the Founder menu', () => {
    const cards = overviewCards(everything);
    expect(cards.map((card) => card.id)).toEqual([
      'staff-access',
      'blocked-messages',
      'pricing',
      'money',
      'trials',
      'switches',
    ]);
    expect(cards.map((card) => card.count)).toEqual([2, 101, 3, 1, null, 4]);
    expect(cards.find((card) => card.id === 'staff-access')?.href).toBe('/founder/access');
    expect(cards.find((card) => card.id === 'money')?.href).toBe('/admin/sales-and-money/money');
    expect(cards.find((card) => card.id === 'staff-access')?.tone).toBe('attention');
    for (const card of cards) expect(card.sentence.length).toBeGreaterThan(10);
  });

  it('say so instead of a zero when a figure could not be read, and link a switched off board to its switch', () => {
    const cards = overviewCards({
      staffRequests: null,
      operations: null,
      moneyAlerts: null,
      pricingWaiting: null,
      trials: null,
      switchesChanged: null,
    });
    for (const card of cards) {
      expect(card.count).toBeNull();
      expect(card.sentence).toMatch(/could not be read/);
    }
    const off = overviewCards(everything).find((card) => card.id === 'trials');
    expect(off?.href).toBe('/founder/switches?switch=trial_founder_board_enabled');
  });

  it('read nothing needs the Founder when every count is zero', () => {
    const calm = overviewCards({
      ...everything,
      staffRequests: 0,
      operations: { openSignals: 0, blockedMessages: 0, unresolvedMessages: 0 },
      moneyAlerts: 0,
      pricingWaiting: 0,
    });
    expect(calm.filter((card) => card.tone === 'attention')).toEqual([]);
  });
});

describe('the Founder alert lines', () => {
  it('say what needs the Founder, each with the place to act', () => {
    const lines = founderAlertLines(everything);
    expect(lines.map((line) => line.id)).toEqual(['staff-access', 'pricing', 'money', 'blocked']);
    expect(lines[0]).toMatchObject({
      href: '/founder/access',
      text: '2 staff access requests are waiting for your decision.',
    });
    expect(lines.find((line) => line.id === 'blocked')?.text).toBe(
      '101 messages are blocked and waiting for someone to look.'
    );
  });

  it('are empty when nothing needs anyone, and never carry the customer wording', () => {
    expect(
      founderAlertLines({ staffRequests: 0, operations: { openSignals: 9, blockedMessages: 0, unresolvedMessages: 0 } })
    ).toEqual([]);
    const text = founderAlertLines(everything)
      .map((line) => line.text)
      .join(' ');
    expect(text).not.toMatch(/try or hire/i);
  });
});
