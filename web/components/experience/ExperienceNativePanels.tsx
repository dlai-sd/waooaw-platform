'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S07, S08 (tile list and profile authority on the native page)
// Constitutional basis: C-001, C-059, C-063

import { useEffect, useState } from 'react';
import { currentPointTarget, setPointTarget, subscribePointTarget } from '@/lib/conversation-events';
import { acquisitionCopy } from '@/lib/experience/acquisition/copy';
import { profileView } from '@/lib/experience/acquisition/profile';
import { inductionCopy } from '@/lib/experience/induction/copy';
import { pointOf, selectTile } from '@/lib/experience/induction/tiles';
import { nativeCopy } from '@/lib/native-conversation/copy';
import { findByKind } from '@/lib/native-conversation/outputs';
import { findCarrying, readGoals, readProfile } from '@/lib/native-conversation/panels';
import { readPlan } from '@/lib/native-conversation/trial-outputs';
import { type OutputDeclaration, readPuzzle } from '@/lib/puzzle/declaration';
import { PackagePriorities } from './acquisition/PackagePriorities';
import { ProfileAuthority } from './acquisition/ProfileAuthority';
import { TileList } from './induction/TileList';

// Beside the existing workspace: the words-only list of the jigsaw tiles and the profile as the server declared it. Both read the
// declarations the page already loaded and both point through the same pointing the board and the composer use.
export function ExperienceNativePanels({
  outputs,
  locale,
}: {
  outputs: readonly OutputDeclaration[];
  locale: string;
}) {
  const [pointed, setPointed] = useState(() => currentPointTarget());
  useEffect(() => subscribePointTarget((change) => setPointed(change.target)), []);

  const puzzleDeclaration = findByKind(outputs, 'PUZZLE');
  const puzzle = puzzleDeclaration ? readPuzzle(puzzleDeclaration) : null;
  const profileDeclaration = findCarrying(outputs, 'dimensions', 'PROFILE');
  const goalsDeclaration = findCarrying(outputs, 'goals', 'GOALS');
  const view = profileView(readProfile(profileDeclaration), puzzle);
  const planDeclaration = outputs.find((item) => item.componentKind === 'PLAN' && item.kindVersion === 1);
  const plan = readPlan(planDeclaration);
  if (!puzzle && !profileDeclaration) return null;

  const inPuzzle = pointed && puzzleDeclaration && pointed.outputId === puzzleDeclaration.outputId;
  const inProfile = pointed && profileDeclaration && pointed.outputId === profileDeclaration.outputId;
  const inPlan = pointed && planDeclaration && pointed.outputId === planDeclaration.outputId;
  return (
    <div className="xp-native-panels">
      {puzzle && puzzleDeclaration ? (
        <TileList
          copy={nativeCopy(locale)}
          data={puzzle}
          onSelect={(pieceId) => {
            if (inPuzzle && pointed?.targetId === pieceId) return setPointTarget(null, 'cleared');
            const selection = selectTile(puzzleDeclaration, pieceId);
            if (selection) setPointTarget(pointOf(selection));
          }}
          selectedId={inPuzzle ? pointed.targetId : null}
          xcopy={inductionCopy(locale).copy}
        />
      ) : null}
      <ProfileAuthority
        copy={acquisitionCopy(locale).copy}
        declaration={profileDeclaration}
        goals={goalsDeclaration ? readGoals(goalsDeclaration) : undefined}
        onPoint={(targetId, label) =>
          profileDeclaration && setPointTarget({ outputId: profileDeclaration.outputId, targetId, label })
        }
        pointedId={inProfile ? pointed.targetId : null}
        view={view}
      />
      <PackagePriorities
        copy={acquisitionCopy(locale).copy}
        onPoint={(targetId, label) =>
          planDeclaration && setPointTarget({ outputId: planDeclaration.outputId, targetId, label })
        }
        plan={plan}
        pointedId={inPlan ? pointed.targetId : null}
      />
    </div>
  );
}
