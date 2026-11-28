// Implements: work-contracts/WC-179-login-defects.md WC179-R006 step 1
// Constitutional basis: C-023, C-049, C-059, C-063

import {
  blockedStatus,
  buildTiles,
  countStatus,
  formatMinutes,
  queuedStatus,
  statusLabel,
  summarize,
  whatsAppStatus,
} from './operations-status';

const quiet = {
  whatsApp: 'ACTIVE',
  openSignals: 0,
  blockedMessages: 0,
  unresolvedMessages: 0,
  oldestQueuedMinutes: null,
  oldestBlockedMinutes: null,
};

describe('queued message status (alert above 120 s)', () => {
  it('is green when nothing is queued or the value is absent', () => {
    expect(queuedStatus(null)).toBe('ok');
    expect(queuedStatus(undefined)).toBe('ok');
    expect(queuedStatus(0)).toBe('ok');
  });

  it('is amber above 60 s and red only above 120 s', () => {
    expect(queuedStatus(1)).toBe('ok');
    expect(queuedStatus(1.01)).toBe('watch');
    expect(queuedStatus(2)).toBe('watch');
    expect(queuedStatus(2.01)).toBe('act');
  });

  it('does not guess when the value is not a usable number', () => {
    expect(queuedStatus(Number.NaN)).toBe('unknown');
    expect(queuedStatus(-1)).toBe('unknown');
  });
});

describe('blocked message status (notify at 15 min, page above 30 min)', () => {
  it('is green with none blocked, whatever the age', () => {
    expect(blockedStatus(0, null)).toBe('ok');
    expect(blockedStatus(0, 99)).toBe('ok');
  });

  it('is amber while blocked, and red only above 30 min', () => {
    expect(blockedStatus(1, null)).toBe('watch');
    expect(blockedStatus(1, 5)).toBe('watch');
    expect(blockedStatus(1, 15)).toBe('watch');
    expect(blockedStatus(2, 30)).toBe('watch');
    expect(blockedStatus(2, 30.01)).toBe('act');
  });

  it('is not known when the count is missing', () => {
    expect(blockedStatus(undefined, 40)).toBe('unknown');
    expect(blockedStatus(Number.NaN, null)).toBe('unknown');
  });
});

describe('count and WhatsApp status', () => {
  it('is amber for any unresolved message or open signal, never red', () => {
    expect(countStatus(0)).toBe('ok');
    expect(countStatus(1)).toBe('watch');
    expect(countStatus(500)).toBe('watch');
    expect(countStatus(null)).toBe('unknown');
    expect(countStatus(-3)).toBe('unknown');
  });

  it('is green only when WhatsApp is active', () => {
    expect(whatsAppStatus('ACTIVE')).toBe('ok');
    expect(whatsAppStatus('INACTIVE')).toBe('watch');
    expect(whatsAppStatus('')).toBe('unknown');
    expect(whatsAppStatus(undefined)).toBe('unknown');
  });
});

describe('labels and values', () => {
  it('writes every status out in words', () => {
    expect(statusLabel('ok')).toBe('OK');
    expect(statusLabel('watch')).toBe('Watch');
    expect(statusLabel('act')).toBe('Act now');
    expect(statusLabel('unknown')).toBe('Not known');
  });

  it('shows small ages with a decimal so a value near a limit is not rounded across it', () => {
    expect(formatMinutes(0.4)).toBe('under 1 min');
    expect(formatMinutes(2)).toBe('2 min');
    expect(formatMinutes(2.2)).toBe('2.2 min');
    expect(formatMinutes(9.96)).toBe('10 min');
    expect(formatMinutes(42.4)).toBe('42 min');
  });
});

describe('overview tiles', () => {
  it('reports all clear for a quiet platform', () => {
    const tiles = buildTiles(quiet);
    expect(tiles.map((tile) => tile.status)).toEqual(['ok', 'ok', 'ok', 'ok', 'ok']);
    expect(tiles[0]?.value).toBe('Nothing queued');
    expect(summarize(tiles).headline).toBe('All clear: nothing needs you right now.');
  });

  it('turns each tile from its own field and counts what needs you', () => {
    const tiles = buildTiles({
      ...quiet,
      whatsApp: 'INACTIVE',
      whatsAppReason: 'NOT_ENABLED',
      openSignals: 1,
      blockedMessages: 3,
      oldestBlockedMinutes: 42,
      oldestQueuedMinutes: 2.5,
    });
    const byId = Object.fromEntries(tiles.map((tile) => [tile.id, tile]));
    expect(byId.queued?.status).toBe('act');
    expect(byId.blocked?.status).toBe('act');
    expect(byId.blocked?.value).toBe('3 messages, oldest 42 min');
    expect(byId.unresolved?.status).toBe('ok');
    expect(byId.signals?.value).toBe('1 signal');
    expect(byId.whatsapp?.value).toBe('Not active');
    expect(byId.whatsapp?.note).toBe('Reason: not enabled.');
    expect(summarize(tiles)).toMatchObject({ act: 2, watch: 2, unknown: 0 });
  });

  it('marks values the platform did not report as not known, never as zero', () => {
    const tiles = buildTiles({
      whatsApp: '',
      openSignals: undefined as unknown as number,
      blockedMessages: undefined as unknown as number,
      unresolvedMessages: Number.NaN,
    });
    expect(tiles.filter((tile) => tile.status === 'unknown')).toHaveLength(4);
    expect(tiles.filter((tile) => tile.value === 'Not known')).toHaveLength(4);
    expect(summarize(tiles).headline).toBe('4 not known');
  });

  it('gives every tile a plain-words reason and its rule', () => {
    for (const tile of buildTiles(quiet)) {
      expect(tile.why.length).toBeGreaterThan(20);
      expect(tile.note.length).toBeGreaterThan(0);
    }
  });
});
