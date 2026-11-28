import { render } from '@testing-library/react';
import type { BlockedMessage } from '@/lib/operations-client';
import { StuckSinceLine, stuckSinceLine } from './stuck-since';

const message = (blockedSince: string): BlockedMessage => ({
  outboxId: blockedSince,
  relationshipId: 'r',
  purpose: 'GUEST_DISCOVERY',
  reasonText: 'WhatsApp refused the message.',
  canUnblock: false,
  attemptNumber: 3,
  blockedSince,
  ageMinutes: 1,
});

const now = new Date('2026-11-28T12:00:00Z');

describe('stuckSinceLine', () => {
  it('says how many messages are stuck and since when the oldest one was blocked', () => {
    const blocked = [message('2026-11-24T10:00:00Z'), message('2026-11-22T08:56:00Z'), message('2026-11-27T10:00:00Z')];

    expect(stuckSinceLine('DEAD_LETTER_AGE_BREACH', blocked, now)).toBe('3 messages stuck since 22 Nov');
    expect(stuckSinceLine('DEAD_LETTER_AGE_BREACH', [blocked[1]], now)).toBe('1 message stuck since 22 Nov');
  });

  it('names the year when the oldest message is from an earlier one', () => {
    expect(stuckSinceLine('DEAD_LETTER_AGE_BREACH', [message('2025-12-30T10:00:00Z')], now)).toBe(
      '1 message stuck since 30 Dec 2025'
    );
  });

  it('writes nothing for other alerts or when no blocked message backs the alert', () => {
    expect(stuckSinceLine('IMMEDIATE_FENCE_REQUIRED', [message('2026-11-22T08:56:00Z')], now)).toBeNull();
    expect(stuckSinceLine('DEAD_LETTER_AGE_BREACH', [], now)).toBeNull();
    expect(stuckSinceLine('DEAD_LETTER_AGE_BREACH', null, now)).toBeNull();
    const { container } = render(<StuckSinceLine blocked={[]} signal="DEAD_LETTER_AGE_BREACH" />);
    expect(container).toBeEmptyDOMElement();
  });
});
