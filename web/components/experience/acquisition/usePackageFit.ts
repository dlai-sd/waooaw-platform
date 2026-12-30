'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S08 (D05-02, M03-A06, M03-A07, P02-A05-04)
// Constitutional basis: C-059, C-063

import { useEffect, useState } from 'react';
import { type CapacityLine, loadCapacity } from '@/lib/experience/acquisition/fit';
import { loadPackageFit, type PackageFitView } from '@/lib/native-conversation/package-fit';

// Reads the Business Platform's package-fit state and the existing wallet figures. A read that fails leaves the fit unavailable and
// the capacity absent; neither is ever filled in here.
export function usePackageFit(relationshipId: string) {
  const [fit, setFit] = useState<PackageFitView | null>(null);
  const [capacity, setCapacity] = useState<CapacityLine[] | null>(null);
  useEffect(() => {
    let live = true;
    setFit(null);
    (async () => {
      const [view, lines] = await Promise.all([loadPackageFit(relationshipId), loadCapacity(relationshipId)]);
      if (!live) return;
      setFit(view);
      setCapacity(lines);
    })();
    return () => {
      live = false;
    };
  }, [relationshipId]);
  return { fit, capacity };
}
