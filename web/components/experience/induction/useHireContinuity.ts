'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04 (P02-A03-02 supported refresh)
// Constitutional basis: C-059, C-063

import { useCallback, useEffect, useState } from 'react';
import { carryTrialDraft, draftCarriedEvent } from '@/lib/experience/induction/draft-carry';
import { loadTrialPieces, loadTrialTimeline, type PieceRead } from '@/lib/experience/induction/continuity';
import { loadContinuity, type TrialHireContinuity } from '@/lib/native-conversation/continuity';
import type { StoryData } from '@/lib/native-conversation/trial-outputs';

// Reads the continuity of a hire and then the trial's own outputs for the pieces it references. `refresh` reads both again, which
// is the supported way to ask for a refresh; a read that fails leaves the pieces unavailable, never done.
export function useHireContinuity(relationshipId: string) {
  const [continuity, setContinuity] = useState<TrialHireContinuity | null>(null);
  const [pieces, setPieces] = useState<PieceRead[] | null>(null);
  const [timeline, setTimeline] = useState<StoryData | null | undefined>(undefined);
  const [round, setRound] = useState(0);

  useEffect(() => {
    let live = true;
    setPieces(null);
    setTimeline(undefined);
    (async () => {
      const read = await loadContinuity(relationshipId);
      if (!live) return;
      setContinuity(read);
      try {
        if (carryTrialDraft(read.link?.trialRelationshipId, relationshipId))
          window.dispatchEvent(new CustomEvent(draftCarriedEvent, { detail: relationshipId }));
      } catch {
        // A device that will not store the draft simply keeps the hire's own empty box.
      }
      const [trialPieces, story] = await Promise.all([loadTrialPieces(read), loadTrialTimeline(read)]);
      if (!live) return;
      setPieces(trialPieces);
      setTimeline(story);
    })();
    return () => {
      live = false;
    };
  }, [relationshipId, round]);

  const refresh = useCallback(() => setRound((value) => value + 1), []);
  return { continuity, pieces, timeline, refresh };
}
