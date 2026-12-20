// Implements: work-contracts/WC-065 WC065-05 Founder decision experience
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-05
// Constitutional basis: C-023, C-049, C-059, C-063

import { PricingPageFrame } from '@/components/admin/pricing/PricingPageFrame';
import { OfferabilityWorkbench } from '@/components/founder/OfferabilityWorkbench';
import { FounderCard } from '@/components/founder/page-template';
import { requirePricingPage } from '@/lib/pricing-admin-pages';

export const dynamic = 'force-dynamic';

// The offerability check moved here from Founder home: it is a pricing decision, so it sits under Pricing.
export default async function OfferabilityPage() {
  await requirePricingPage();
  return (
    <PricingPageFrame
      current="/admin/pricing/offerability"
      intro="Check whether a customer price covers what the agent costs to run, before you offer it."
      title="Offerability"
    >
      <FounderCard>
        <OfferabilityWorkbench />
      </FounderCard>
    </PricingPageFrame>
  );
}
