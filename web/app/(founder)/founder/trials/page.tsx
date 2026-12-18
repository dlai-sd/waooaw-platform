// Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.8 (WC220-R036, WC220-R048)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063, C-065

import { TrialEconomicsBoard } from '@/components/founder/TrialEconomicsBoard';
import { founderRead, requireFounderPage } from '@/lib/api/founder-server';
import { type BoardState, readBoard, trialSwitches, validCohort } from '@/lib/api/founder-trials';
import './founder-trials.css';

export const dynamic = 'force-dynamic';

// The board reads one Business Platform endpoint behind the Founder gate. A server that does not have it yet answers 404, 405 or
// 501: the page then says "not available yet" and shows no figure of its own.
const notThereYet = new Set([404, 405, 501]);

export default async function FounderTrialsPage({
  searchParams,
}: { searchParams: Promise<{ cohort?: string | string[] }> }) {
  const { accessToken } = await requireFounderPage();
  const query = await searchParams;
  const cohort = validCohort(Array.isArray(query.cohort) ? query.cohort[0] : query.cohort);
  const [economics, switches] = await Promise.all([
    founderRead<unknown>(accessToken, `trial-economics${cohort ? `?cohort=${encodeURIComponent(cohort)}` : ''}`),
    founderRead<unknown>(accessToken, 'switches'),
  ]);
  let state: BoardState = { kind: 'error' };
  if (economics.ok) {
    state = readBoard(economics.data);
  } else if (notThereYet.has(economics.status)) {
    state = { kind: 'not-available-yet' };
  }
  return (
    <TrialEconomicsBoard cohort={cohort} state={state} switches={switches.ok ? trialSwitches(switches.data) : null} />
  );
}
