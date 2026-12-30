'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04, S08 (hire continuity and package fit on the native page)
// Constitutional basis: C-001, C-059

import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { currentPointTarget, subscribePointTarget } from '@/lib/conversation-events';
import type { CardPackage } from '@/lib/native-conversation/packages';
import { fitView } from '@/lib/experience/acquisition/fit';
import { acquisitionCopy } from '@/lib/experience/acquisition/copy';
import { hireTiming, isEmployed } from '@/lib/experience/induction/continuity';
import { inductionCopy } from '@/lib/experience/induction/copy';
import { experienceCopy } from '@/lib/experience/copy';
import type { NativeTrialFacts } from '@/lib/native-conversation/trial';
import type { PuzzleData } from '@/lib/puzzle/declaration';
import { PackageFitCard } from './acquisition/PackageFitCard';
import { usePackageFit } from './acquisition/usePackageFit';
import { ContinuityPanel } from './induction/ContinuityPanel';
import { InductionWelcome } from './induction/InductionWelcome';
import { useHireContinuity } from './induction/useHireContinuity';

// The hire side of the native page: one welcome for a confirmed employment, what carried over from the trial, and whether the
// package fits. Each part reads an authoritative server answer; none is computed here, and an unavailable piece says so.
export function ExperienceHirePanels({
  relationshipId,
  locale,
  hired,
  trial,
  puzzle,
  packages,
}: {
  relationshipId: string;
  locale: string;
  hired: boolean;
  trial: NativeTrialFacts;
  puzzle: PuzzleData | null;
  packages: readonly CardPackage[];
}) {
  const router = useRouter();
  const copy = inductionCopy(locale).copy;
  const acquisition = acquisitionCopy(locale).copy;
  const { continuity, pieces, timeline, refresh } = useHireContinuity(relationshipId);
  const { fit, capacity } = usePackageFit(relationshipId);
  const [pointed, setPointed] = useState(() => currentPointTarget());
  useEffect(() => subscribePointTarget((change) => setPointed(change.target)), []);
  const employed = isEmployed(hired, trial);
  if (!hired) return null;
  return (
    <div className="xp-hire-panels">
      <InductionWelcome
        copy={copy}
        employed={employed}
        relationshipId={relationshipId}
        timing={hireTiming(puzzle?.phase)}
      />
      <ContinuityPanel
        continuity={continuity}
        copy={copy}
        locale={locale}
        onRefresh={refresh}
        pieces={pieces}
        pointed={pointed}
        timeline={timeline}
        xpCopy={experienceCopy(locale).copy}
      />
      <PackageFitCard
        capacity={capacity}
        copy={acquisition}
        disclaimer={fit?.recommendation?.disclaimer}
        fit={fit ? fitView(fit, packages) : null}
        locale={locale}
        onAskEvidence={() => router.push(`/relationships/${encodeURIComponent(relationshipId)}`)}
      />
    </div>
  );
}
