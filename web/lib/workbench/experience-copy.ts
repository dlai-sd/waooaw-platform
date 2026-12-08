'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R004, WC205-R013
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)
// The words of the repainted workbench in the customer's language. The page language is read from the document, as the
// completeness parts do, so the copy follows the language the customer chose without a prop on every component.

import { useEffect, useState } from 'react';
import { resolveLocale, type SupportedLocale } from '@/lib/preferences';
import { experienceEnglish, type ExperienceCopy } from './experience-copy.en';
import { experienceTranslations } from './experience-copy.translations';

export function getExperienceCopy(locale: SupportedLocale): ExperienceCopy {
  return locale === 'en' ? experienceEnglish : experienceTranslations[locale];
}

/** Fills {name}-style placeholders. A value that is not given stays as written so a mistake is visible, never blank. */
export function fill(template: string, values: Record<string, string | number> = {}): string {
  return template.replace(/\{(\w+)\}/g, (whole, key: string) => (key in values ? String(values[key]) : whole));
}

export function useExperienceCopy(): ExperienceCopy {
  const [copy, setCopy] = useState<ExperienceCopy>(experienceEnglish);
  useEffect(() => {
    setCopy(getExperienceCopy(resolveLocale(document.documentElement.lang)));
  }, []);
  return copy;
}
