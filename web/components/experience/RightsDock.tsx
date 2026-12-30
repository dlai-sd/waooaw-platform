// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S13 (M05-A12, CSA-A01-01, AR-01-01, M01-08)
// Constitutional basis: C-001, C-023, C-059

import { EmergencyStop } from '@/components/constitutional/EmergencyStop';
import type { ExperienceCopy } from '@/lib/experience/copy';
import { rightsFor } from '@/lib/experience/rights';
import { StatusChip } from './StatusChip';

// The direct rights: plain links and the existing stop control. Nothing here calls a model, so it renders the same when
// the relationship is stopped, access is denied or inference is unavailable. No consent-withdraw control exists (no owner route).
export function RightsDock({
  activeSessionIds = [],
  copy,
  relationshipId,
  stopped = false,
}: {
  activeSessionIds?: string[];
  copy: ExperienceCopy;
  relationshipId: string;
  stopped?: boolean;
}) {
  return (
    <nav aria-label={copy.rightsRegion} className="xp-rights" id="xp-rights">
      <h2 className="xp-rights-title">{copy.rightsRegion}</h2>
      <p className="xp-rights-intro">{copy.rightsIntro}</p>
      <ul>
        {rightsFor(relationshipId, { stopped }).map((right) => (
          <li data-right={right.id} key={right.id}>
            {right.id === 'STOP' && !stopped ? (
              <EmergencyStop activeSessionIds={activeSessionIds} contractId={relationshipId} />
            ) : right.href ? (
              <a href={right.href}>{copy[right.labelKey as keyof ExperienceCopy]}</a>
            ) : (
              <span>{copy[right.labelKey as keyof ExperienceCopy]}</span>
            )}
            <StatusChip copy={copy} state={right.availability} />
          </li>
        ))}
      </ul>
    </nav>
  );
}
