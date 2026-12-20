'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008, WC220-R019)
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003
// Constitutional basis: C-001, C-059, C-101
// Constitutional basis: C-059, C-063, C-101

import { useEffect, useState } from 'react';
import { buildPublicNotice } from '@/lib/public-notice';
import { forgetOurWebsite, readOurWebsite } from '@/lib/registration-site';
import { AcquisitionContinuation, type AcquisitionContinuationProps } from './AcquisitionContinuation';

type Props = AcquisitionContinuationProps & { locale?: string };

// The owner's language when the page did not pass one: the page's own.
const pageLanguage = () => (typeof document === 'undefined' ? undefined : document.documentElement.lang || undefined);

// The trial start path. The owner has already accepted the terms checkbox, which also states that the agent reads the public pages,
// so the same consent record goes with the start, with the website given at sign-up if there is one. There is no separate screen.
export function TrialStart({ locale, ...continuation }: Props) {
  const [notice] = useState(() => buildPublicNotice(locale ?? pageLanguage(), readOurWebsite()));
  useEffect(() => forgetOurWebsite(), []);
  return <AcquisitionContinuation {...continuation} publicNotice={notice} />;
}
