// Implements: work-contracts/WC-232-native-ai-customer-experience.md (runtime activation switches)
// Constitutional basis: C-059

// Presentation switches only, read per request from the container environment (the same pattern as WC120_CONVERSATION_ENABLED).
// They choose which presentation is drawn and are never an authorisation input: authority is enforced server-side.
export type ExperienceFlags = {
  experience: boolean;
  intentFirst: boolean;
  retireSkillSelector: boolean;
  retireRelationshipBody: boolean;
  retireMaturityScore: boolean;
};

export const noFlags: ExperienceFlags = {
  experience: false,
  intentFirst: false,
  retireSkillSelector: false,
  retireRelationshipBody: false,
  retireMaturityScore: false,
};

export function readExperienceFlags(env: Record<string, string | undefined> = process.env): ExperienceFlags {
  return {
    experience: env.WC232_EXPERIENCE_ENABLED === 'true',
    intentFirst: env.WC232_INTENT_FIRST_ENABLED === 'true',
    retireSkillSelector: env.WC232_RETIRE_LEGACY_SKILL_SELECTOR === 'true',
    retireRelationshipBody: env.WC232_RETIRE_LEGACY_RELATIONSHIP_BODY === 'true',
    retireMaturityScore: env.WC232_RETIRE_LEGACY_MATURITY_SCORE === 'true',
  };
}
