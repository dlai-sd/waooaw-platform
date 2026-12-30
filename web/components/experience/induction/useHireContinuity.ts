'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04 (P02-A03-02 supported refresh)
// Constitutional basis: C-059, C-063

import { useCallback, useEffect, useState } from 'react';
import { loadTrialPieces, type PieceRead } from '@/lib/experience/induction/continuity';
import { loadContinuity, type TrialHireContinuity } from '@/lib/native-conversation/continuity';

// Reads the continuity of a hire and then the trial's own outputs for the pieces it references. `refresh` reads both again, which
// is the supported way to ask for a refresh; a read that fails leaves the pieces unavailable, never done.
export function useHireContinuity(relationshipId: string) {
  const [continuity, setContinuity] = useState<TrialHireContinuity | null>(null);
  const [pieces, setPieces] = useState<PieceRead[] | null>(null);
  const [round, setRound] = useState(0);

  useEffect(() => {
    let live = true;
    setPieces(null);
    (async () => {
      const read = await loadContinuity(relationshipId);
      if (!live) return;
      setContinuity(read);
      const trialPieces = await loadTrialPieces(read);
      if (live) setPieces(trialPieces);
    })();
    return () => {
      live = false;
    };
  }, [relationshipId, round]);

  const refresh = useCallback(() => setRound((value) => value + 1), []);
  return { continuity, pieces, refresh };
}
