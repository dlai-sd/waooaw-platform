// Implements: work-contracts/WC-232-native-ai-customer-experience.md (runtime activation switches)
// Constitutional basis: C-059

import { noFlags, readExperienceFlags } from './flags';

describe('readExperienceFlags', () => {
  it('is all false when nothing is set', () => {
    expect(readExperienceFlags({})).toEqual(noFlags);
  });

  it('is true only for the exact string "true"', () => {
    for (const value of ['True', 'TRUE', '1', 'yes', ' true', '', 'false']) {
      expect(readExperienceFlags({ WC232_EXPERIENCE_ENABLED: value }).experience).toBe(false);
    }
    expect(readExperienceFlags({ WC232_EXPERIENCE_ENABLED: 'true' }).experience).toBe(true);
  });

  it('maps each environment name to its own flag', () => {
    expect(readExperienceFlags({ WC232_INTENT_FIRST_ENABLED: 'true' })).toEqual({ ...noFlags, intentFirst: true });
    expect(readExperienceFlags({ WC232_RETIRE_LEGACY_SKILL_SELECTOR: 'true' })).toEqual({
      ...noFlags,
      retireSkillSelector: true,
    });
    expect(readExperienceFlags({ WC232_RETIRE_LEGACY_RELATIONSHIP_BODY: 'true' })).toEqual({
      ...noFlags,
      retireRelationshipBody: true,
    });
    expect(readExperienceFlags({ WC232_RETIRE_LEGACY_MATURITY_SCORE: 'true' })).toEqual({
      ...noFlags,
      retireMaturityScore: true,
    });
  });
});
