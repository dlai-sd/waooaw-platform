'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04 (D06-01..04, M02-A06-01, M02-A06-02, J03-05, P02-A06-03)
// Constitutional basis: C-059, C-063

import { useEffect, useState } from 'react';
import type { InductionCopy } from '@/lib/experience/induction/copy';
import { type HireTiming, markWelcomeSeen, welcomeDue, welcomeSeen } from '@/lib/experience/induction/continuity';
import './induction.css';

const nextLine = (copy: InductionCopy, timing: HireTiming): string =>
  ({
    BEFORE: copy.welcomeNextBefore,
    DURING: copy.welcomeNextDuring,
    AFTER: copy.welcomeNextAfter,
    UNKNOWN: copy.welcomeNextUnknown,
  })[timing];

// One welcome for one confirmed employment, whether the hire came before, during or after the profiling. It thanks the
// customer, shows excitement and speaks of our business, in a few lines. It is not shown for a trial, for free profiling or
// for a payment that is still pending (the caller passes `employed` only for a confirmed employment).
export function InductionWelcome({
  relationshipId,
  copy,
  employed,
  timing,
  storage,
}: {
  relationshipId: string;
  copy: InductionCopy;
  employed: boolean;
  timing: HireTiming;
  storage?: Pick<Storage, 'getItem' | 'setItem'>;
}) {
  const [visible, setVisible] = useState(false);
  // The marker is written as the welcome appears, so a reload never shows it a second time.
  // biome-ignore lint/correctness/useExhaustiveDependencies: the welcome is decided once for each relationship and employment
  useEffect(() => {
    if (!welcomeDue({ employed, seen: welcomeSeen(relationshipId, storage) })) return;
    markWelcomeSeen(relationshipId, storage);
    setVisible(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [relationshipId, employed]);

  if (!visible) return null;
  return (
    <section aria-labelledby="xi-welcome-title" className="xi-welcome">
      <h2 id="xi-welcome-title">{copy.welcomeTitle}</h2>
      <p>{copy.welcomeLine}</p>
      <p>{nextLine(copy, timing)}</p>
      <button onClick={() => setVisible(false)} type="button">
        {copy.welcomeDismiss}
      </button>
    </section>
  );
}
