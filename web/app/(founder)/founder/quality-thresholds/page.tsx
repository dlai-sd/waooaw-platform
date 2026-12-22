// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.4
// Constitutional basis: C-009, C-049, C-059, C-063, C-065

import { FounderQualityThresholds } from '@/components/founder/FounderQualityThresholds';
import { FounderPage } from '@/components/founder/page-template';

export const dynamic = 'force-dynamic';

export default function FounderQualityThresholdsPage() {
  return (
    <FounderPage
      intro="Set how good each professional must be before it can work for a customer. The values start from our own measurements; change any of them here. Only you, the Founder, can change them, every change needs a multi-factor sign-in, and every change is recorded."
      title="Quality thresholds"
    >
      <FounderQualityThresholds />
    </FounderPage>
  );
}
