'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008, WC220-R019)
// Constitutional basis: C-001, C-059, C-101

import { useState } from 'react';
import { AcquisitionContinuation, type AcquisitionContinuationProps } from './AcquisitionContinuation';
import { type NoticeDecision, PublicNoticeStep } from './PublicNoticeStep';

type Props = AcquisitionContinuationProps & { locale?: string };

// The owner's language when the page did not pass one: the page's own.
const pageLanguage = () => (typeof document === 'undefined' ? undefined : document.documentElement.lang || undefined);

// The trial start path: the notice is shown before anything starts, the choice is made, and only then does the delivered continuation
// run. Agreeing sends the notice with the start; "Not yet" starts the same trial with none, so the agent reads no public page.
export function TrialStartWithNotice({ locale, ...continuation }: Props) {
  const [decision, setDecision] = useState<NoticeDecision | null>(null);
  if (!decision) return <PublicNoticeStep locale={locale ?? pageLanguage()} onDecide={setDecision} />;
  return (
    <AcquisitionContinuation
      {...continuation}
      publicNotice={decision.kind === 'agreed' ? decision.notice : undefined}
    />
  );
}
