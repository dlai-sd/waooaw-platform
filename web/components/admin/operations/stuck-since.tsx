import type { BlockedMessage } from '@/lib/operations-client';

const dayOf = (value: Date, now: Date) =>
  value.toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    ...(value.getFullYear() === now.getFullYear() ? {} : { year: 'numeric' }),
  });

/** "3 messages stuck since 22 Nov" for the standing dead-letter alert; null when the blocked list does not back it. */
export function stuckSinceLine(signal: string, blocked: BlockedMessage[] | null, now = new Date()): string | null {
  if (signal !== 'DEAD_LETTER_AGE_BREACH' || blocked === null || blocked.length === 0) return null;
  const oldest = Math.min(...blocked.map((message) => new Date(message.blockedSince).getTime()));
  if (Number.isNaN(oldest)) return null;
  const noun = blocked.length === 1 ? 'message' : 'messages';
  return `${blocked.length} ${noun} stuck since ${dayOf(new Date(oldest), now)}`;
}

export function StuckSinceLine({ signal, blocked }: { signal: string; blocked: BlockedMessage[] | null }) {
  const line = stuckSinceLine(signal, blocked);
  return line ? <p>{line}</p> : null;
}
