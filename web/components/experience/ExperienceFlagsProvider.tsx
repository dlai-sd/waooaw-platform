'use client';
// Implements: work-contracts/WC-232-native-ai-customer-experience.md (runtime activation switches)
// Constitutional basis: C-059

import { createContext, useContext, type ReactNode } from 'react';
import { type ExperienceFlags, noFlags } from '@/lib/experience/flags';

const ExperienceFlagsContext = createContext<ExperienceFlags>(noFlags);

export function ExperienceFlagsProvider({ flags, children }: { flags: ExperienceFlags; children: ReactNode }) {
  return <ExperienceFlagsContext.Provider value={flags}>{children}</ExperienceFlagsContext.Provider>;
}

export function useExperienceFlags(): ExperienceFlags {
  return useContext(ExperienceFlagsContext);
}
