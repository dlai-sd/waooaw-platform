// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S16 (WC232-R016)
// Constitutional basis: C-059

// Retirement controls: built before qualification, inactive until integrated parity is demonstrated. A legacy path is retired
// only when (a) its parity record is PASS, set after the consolidated qualification shows the journeys it carries pass on the
// new path, and (b) its build-time switch is on. Either one missing leaves the legacy path as the safe path. Nothing here
// deletes a safeguard or historical data; it only chooses which presentation is drawn.
export type LegacyPath = 'LEGACY_SKILL_SELECTOR' | 'LEGACY_RELATIONSHIP_BODY' | 'LEGACY_MATURITY_SCORE';

export type ParityStatus = 'NOT_DEMONSTRATED' | 'PASS' | 'FAIL';

export type ParityRecord = {
  journeys: readonly string[];
  status: ParityStatus;
  evidence: string | null;
};

// Every path starts NOT_DEMONSTRATED. The lead changes a status to PASS only with the qualification evidence reference.
export const parity: Record<LegacyPath, ParityRecord> = {
  LEGACY_SKILL_SELECTOR: { journeys: ['J02', 'J05'], status: 'NOT_DEMONSTRATED', evidence: null },
  LEGACY_RELATIONSHIP_BODY: {
    journeys: ['J01', 'J03', 'J04', 'J06', 'J07', 'J08', 'J09'],
    status: 'NOT_DEMONSTRATED',
    evidence: null,
  },
  LEGACY_MATURITY_SCORE: { journeys: ['J02', 'J04'], status: 'NOT_DEMONSTRATED', evidence: null },
};

type Switches = Partial<Record<LegacyPath, string | undefined>>;

// Next inlines process.env.NEXT_PUBLIC_* only for literal property reads, so each switch is read by name here.
const buildSwitches: Switches = {
  LEGACY_SKILL_SELECTOR: process.env.NEXT_PUBLIC_WC232_RETIRE_LEGACY_SKILL_SELECTOR,
  LEGACY_RELATIONSHIP_BODY: process.env.NEXT_PUBLIC_WC232_RETIRE_LEGACY_RELATIONSHIP_BODY,
  LEGACY_MATURITY_SCORE: process.env.NEXT_PUBLIC_WC232_RETIRE_LEGACY_MATURITY_SCORE,
};

export function retirementActive(
  path: LegacyPath,
  records: Record<LegacyPath, ParityRecord> = parity,
  switches: Switches = buildSwitches
): boolean {
  const record = records[path];
  return record.status === 'PASS' && record.evidence !== null && record.evidence !== '' && switches[path] === 'true';
}
