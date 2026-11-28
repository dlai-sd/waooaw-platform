// Implements: work-contracts/WC-179-login-defects.md WC179-R006 step 1
// Constitutional basis: C-023, C-049, C-059, C-063

import type { OverviewView } from '@/lib/operations-client';

export type TileStatus = 'ok' | 'watch' | 'act' | 'unknown';

// The limits the Business Platform pages on (ConversationOperationsService.cs): oldest queued message over 120 s,
// unresolved over 15 min, blocked over 15 min (notify) and over 30 min (page). Amber is an early warning at half the
// queued limit; the platform raises no alert there.
export const QUEUED_PAGE_SECONDS = 120;
export const QUEUED_WATCH_SECONDS = 60;
export const UNRESOLVED_PAGE_MINUTES = 15;
export const BLOCKED_NOTIFY_MINUTES = 15;
export const BLOCKED_PAGE_MINUTES = 30;

export type OverviewTileInput = Pick<
  OverviewView,
  | 'whatsApp'
  | 'whatsAppReason'
  | 'openSignals'
  | 'blockedMessages'
  | 'unresolvedMessages'
  | 'oldestQueuedMinutes'
  | 'oldestBlockedMinutes'
>;

export type OverviewTile = {
  id: 'queued' | 'blocked' | 'unresolved' | 'signals' | 'whatsapp';
  title: string;
  value: string;
  status: TileStatus;
  note: string;
  why: string;
};

const statusText: Record<TileStatus, string> = {
  ok: 'OK',
  watch: 'Watch',
  act: 'Act now',
  unknown: 'Not known',
};

export const statusLabel = (status: TileStatus) => statusText[status];

// A missing value means the platform did not report it; a number that is not a usable count is not shown as zero.
const usable = (value: number | null | undefined): value is number =>
  typeof value === 'number' && Number.isFinite(value) && value >= 0;

export function queuedStatus(oldestQueuedMinutes: number | null | undefined): TileStatus {
  if (oldestQueuedMinutes == null) return 'ok';
  if (!usable(oldestQueuedMinutes)) return 'unknown';
  const seconds = oldestQueuedMinutes * 60;
  if (seconds > QUEUED_PAGE_SECONDS) return 'act';
  return seconds > QUEUED_WATCH_SECONDS ? 'watch' : 'ok';
}

export function blockedStatus(
  blockedMessages: number | null | undefined,
  oldestBlockedMinutes: number | null | undefined
): TileStatus {
  if (!usable(blockedMessages)) return 'unknown';
  if (blockedMessages === 0) return 'ok';
  if (usable(oldestBlockedMinutes) && oldestBlockedMinutes > BLOCKED_PAGE_MINUTES) return 'act';
  return 'watch';
}

// The overview reports how many messages are unresolved but not how old they are, so the 15 minute page limit
// cannot be judged here: any unresolved message is a watch, never a red.
export function countStatus(count: number | null | undefined): TileStatus {
  if (!usable(count)) return 'unknown';
  return count === 0 ? 'ok' : 'watch';
}

export function whatsAppStatus(state: string | null | undefined): TileStatus {
  if (!state) return 'unknown';
  return state === 'ACTIVE' ? 'ok' : 'watch';
}

export function formatMinutes(minutes: number): string {
  if (minutes < 1) return 'under 1 min';
  return `${minutes < 10 ? Number(minutes.toFixed(1)) : Math.round(minutes)} min`;
}

const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`;
const reasonText = (reason: string | null | undefined) =>
  reason ? reason.replaceAll('_', ' ').toLowerCase() : 'unknown';

function countValue(count: number | null | undefined, one: string, many: string): string {
  return usable(count) ? plural(count, one, many) : 'Not known';
}

function queuedValue(minutes: number | null | undefined): string {
  if (minutes == null) return 'Nothing queued';
  return usable(minutes) ? formatMinutes(minutes) : 'Not known';
}

function blockedValue(count: number | null | undefined, oldestMinutes: number | null | undefined): string {
  if (!usable(count)) return 'Not known';
  const text = plural(count, 'message', 'messages');
  return count > 0 && usable(oldestMinutes) ? `${text}, oldest ${formatMinutes(oldestMinutes)}` : text;
}

function whatsAppValue(status: TileStatus): string {
  if (status === 'unknown') return 'Not known';
  return status === 'ok' ? 'Active' : 'Not active';
}

function whatsAppNote(status: TileStatus, reason: string | null | undefined): string {
  return status === 'watch' ? `Reason: ${reasonText(reason)}.` : 'Switched on at the end of each deployment.';
}

const why = {
  queued: 'A message waiting this long means sending has stalled and customers are not hearing from us.',
  blocked: 'WhatsApp refused these messages. They stay stuck until you retry, close or mark them undeliverable.',
  unresolved: 'We do not know whether these were delivered, so a customer may be waiting or may get a duplicate.',
  signals: 'The platform raised these about itself and nobody has closed them yet.',
  whatsapp:
    'Registration codes and guest messages travel by WhatsApp; while it is off none are sent and blocked messages cannot be retried.',
} as const;

export function buildTiles(input: OverviewTileInput): OverviewTile[] {
  const whatsApp = whatsAppStatus(input.whatsApp);
  return [
    {
      id: 'queued',
      title: 'Oldest queued message',
      value: queuedValue(input.oldestQueuedMinutes),
      status: queuedStatus(input.oldestQueuedMinutes),
      note: `Alert above ${QUEUED_PAGE_SECONDS / 60} min; watch above ${QUEUED_WATCH_SECONDS / 60} min.`,
      why: why.queued,
    },
    {
      id: 'blocked',
      title: 'Blocked messages',
      value: blockedValue(input.blockedMessages, input.oldestBlockedMinutes),
      status: blockedStatus(input.blockedMessages, input.oldestBlockedMinutes),
      note: `You are told after ${BLOCKED_NOTIFY_MINUTES} min and paged after ${BLOCKED_PAGE_MINUTES} min.`,
      why: why.blocked,
    },
    {
      id: 'unresolved',
      title: 'Unresolved messages',
      value: countValue(input.unresolvedMessages, 'message', 'messages'),
      status: countStatus(input.unresolvedMessages),
      note: `Paged after ${UNRESOLVED_PAGE_MINUTES} min unresolved; the overview shows the count, not the age.`,
      why: why.unresolved,
    },
    {
      id: 'signals',
      title: 'Open signals',
      value: countValue(input.openSignals, 'signal', 'signals'),
      status: countStatus(input.openSignals),
      note: 'Any open signal is a watch; there is no time limit.',
      why: why.signals,
    },
    {
      id: 'whatsapp',
      title: 'WhatsApp',
      value: whatsAppValue(whatsApp),
      status: whatsApp,
      note: whatsAppNote(whatsApp, input.whatsAppReason),
      why: why.whatsapp,
    },
  ];
}

export type OverviewSummary = { act: number; watch: number; unknown: number; headline: string };

export function summarize(tiles: readonly OverviewTile[]): OverviewSummary {
  const count = (status: TileStatus) => tiles.filter((tile) => tile.status === status).length;
  const act = count('act');
  const watch = count('watch');
  const unknown = count('unknown');
  const parts = [
    act > 0 ? `${act} to act on now` : null,
    watch > 0 ? `${watch} to watch` : null,
    unknown > 0 ? `${unknown} not known` : null,
  ].filter((part): part is string => part !== null);
  const headline = parts.length === 0 ? 'All clear: nothing needs you right now.' : parts.join(', ');
  return { act, watch, unknown, headline };
}
