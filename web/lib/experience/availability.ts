// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S01, S13, S15 (WC232 WP1)
// Constitutional basis: C-023, C-059

// The truthful state of any capability the experience shows. Only AVAILABLE counts as delivered: an unknown, simulated,
// flagged-off, unrouted, stopped, forbidden or stale capability is named as such and is never counted as done.
export const AVAILABILITY_STATES = [
  'AVAILABLE',
  'UNKNOWN_INTERIM',
  'UNAVAILABLE_FLAG_OFF',
  'UNAVAILABLE_NO_ROUTE',
  'STOPPED',
  'FORBIDDEN',
  'STALE',
] as const;
export type Availability = (typeof AVAILABILITY_STATES)[number];

export type AvailabilityCopyKey =
  | 'availabilityAvailable'
  | 'availabilityUnknown'
  | 'availabilityFlagOff'
  | 'availabilityNoRoute'
  | 'availabilityStopped'
  | 'availabilityForbidden'
  | 'availabilityStale';

const copyKeys: Record<Availability, AvailabilityCopyKey> = {
  AVAILABLE: 'availabilityAvailable',
  UNKNOWN_INTERIM: 'availabilityUnknown',
  UNAVAILABLE_FLAG_OFF: 'availabilityFlagOff',
  UNAVAILABLE_NO_ROUTE: 'availabilityNoRoute',
  STOPPED: 'availabilityStopped',
  FORBIDDEN: 'availabilityForbidden',
  STALE: 'availabilityStale',
};

export const availabilityCopyKey = (state: Availability): AvailabilityCopyKey => copyKeys[state];

// The one delivery rule: nothing but AVAILABLE is delivered.
export const countsAsDelivered = (state: Availability): boolean => state === 'AVAILABLE';

// A non-colour status cue (ADD-32): every state has a distinct glyph and word as well as any colour.
const glyphs: Record<Availability, string> = {
  AVAILABLE: '✓',
  UNKNOWN_INTERIM: '?',
  UNAVAILABLE_FLAG_OFF: '⊘',
  UNAVAILABLE_NO_ROUTE: '⊘',
  STOPPED: '■',
  FORBIDDEN: '✕',
  STALE: '↻',
};
export const availabilityGlyph = (state: Availability): string => glyphs[state];

export function isAvailability(value: unknown): value is Availability {
  return typeof value === 'string' && (AVAILABILITY_STATES as readonly string[]).includes(value);
}

// Reduces what a relationship and a capability report to one state. A stopped relationship outranks everything else;
// a missing report is UNKNOWN_INTERIM, never AVAILABLE.
export function resolveAvailability(input: {
  relationshipStopped?: boolean;
  forbidden?: boolean;
  stale?: boolean;
  flagOn?: boolean | null;
  hasRoute?: boolean;
  reported?: Availability | null;
}): Availability {
  if (input.relationshipStopped) return 'STOPPED';
  if (input.forbidden) return 'FORBIDDEN';
  if (input.hasRoute === false) return 'UNAVAILABLE_NO_ROUTE';
  if (input.flagOn === false) return 'UNAVAILABLE_FLAG_OFF';
  if (input.stale) return 'STALE';
  return input.reported ?? 'UNKNOWN_INTERIM';
}
