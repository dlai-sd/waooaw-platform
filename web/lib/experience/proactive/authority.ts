// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S11 (M05-A04-01..04, J07-04, R07-03)
// Constitutional basis: C-001, C-023, C-059

import type { StandingAuthorityState } from '@/lib/experience/proactive/model';

// DelegatedAutonomyService.StatusAsync answers { state, revision, capturedVia, allowed[] } with state ACTIVE | PAUSED |
// REVOKED | NOT_GRANTED (employer only: 404 for others, 503 when unavailable). NOT_GRANTED means no standing authority was
// ever recorded, so there is nothing to fence; it is reported as UNKNOWN, as is any missing, failed or unrecognised answer.
// Only PAUSED and REVOKED fence pending work.
export function authorityFromDelegation(status: number, body: unknown): StandingAuthorityState {
  if (status < 200 || status >= 300 || body === null || typeof body !== 'object') return 'UNKNOWN';
  const state = (body as { state?: unknown }).state;
  return state === 'ACTIVE' || state === 'PAUSED' || state === 'REVOKED' ? state : 'UNKNOWN';
}
