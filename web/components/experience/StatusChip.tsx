// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S13, S15 (ADD-32)
// Constitutional basis: C-001, C-059

import { availabilityCopyKey, availabilityGlyph, type Availability } from '@/lib/experience/availability';
import type { ExperienceCopy } from '@/lib/experience/copy';

// Status is a glyph and a word as well as any colour (ADD-32); the glyph is decoration, the word is the content.
export function StatusChip({ copy, state }: { copy: ExperienceCopy; state: Availability }) {
  return (
    <span className="xp-status" data-state={state}>
      <span aria-hidden="true">{availabilityGlyph(state)}</span> {copy[availabilityCopyKey(state)]}
    </span>
  );
}
