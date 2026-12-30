// covers CSA-A07-01 (a legacy path retires only on demonstrated parity)
// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S16 (WC232-R016; CSA-A07, AR-11)
// Constitutional basis: C-059

import { type LegacyPath, type ParityRecord, parity, retirementActive } from './retirement';

const records = (status: ParityRecord['status'], evidence: string | null): Record<LegacyPath, ParityRecord> => ({
  LEGACY_SKILL_SELECTOR: { journeys: ['J02'], status, evidence },
  LEGACY_RELATIONSHIP_BODY: { journeys: ['J01'], status, evidence },
  LEGACY_MATURITY_SCORE: { journeys: ['J02'], status, evidence },
});
const on = { LEGACY_SKILL_SELECTOR: 'true', LEGACY_RELATIONSHIP_BODY: 'true', LEGACY_MATURITY_SCORE: 'true' };

describe('retirement controls (inactive until parity is demonstrated)', () => {
  it('ships with every legacy path not demonstrated, so nothing is retired', () => {
    for (const record of Object.values(parity)) expect(record.status).toBe('NOT_DEMONSTRATED');
    expect(retirementActive('LEGACY_SKILL_SELECTOR', parity, on)).toBe(false);
  });

  it('stays inactive with parity PASS but the switch off', () => {
    expect(retirementActive('LEGACY_SKILL_SELECTOR', records('PASS', 'qualification run 1'), {})).toBe(false);
  });

  it('stays inactive with the switch on but parity not PASS or without evidence', () => {
    expect(retirementActive('LEGACY_SKILL_SELECTOR', records('FAIL', 'x'), on)).toBe(false);
    expect(retirementActive('LEGACY_SKILL_SELECTOR', records('PASS', null), on)).toBe(false);
    expect(retirementActive('LEGACY_SKILL_SELECTOR', records('PASS', ''), on)).toBe(false);
  });

  it('activates only with parity PASS, recorded evidence and the switch on', () => {
    expect(retirementActive('LEGACY_SKILL_SELECTOR', records('PASS', 'qualification run 1'), on)).toBe(true);
  });
});
