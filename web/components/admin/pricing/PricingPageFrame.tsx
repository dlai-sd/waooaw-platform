// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-05
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-03, F-07
// Constitutional basis: C-023, C-059, C-063, C-088

import { FounderPage } from '@/components/founder/page-template';
import type { ReactNode } from 'react';

// Packages and Offerability are tabs of Pricing; neither is a menu entry of its own.
export const pricingSections = [
  { href: '/admin/pricing', label: 'Overview' },
  { href: '/admin/pricing/rates', label: 'Rates' },
  { href: '/admin/pricing/packages', label: 'Packages' },
  { href: '/admin/pricing/policy', label: 'Policy' },
  { href: '/admin/pricing/grants', label: 'Grants' },
  { href: '/admin/pricing/budgets', label: 'Budgets' },
  { href: '/admin/pricing/coupons', label: 'Coupons' },
  { href: '/admin/pricing/dashboard', label: 'Funding and margin' },
  { href: '/admin/pricing/offerability', label: 'Offerability' },
] as const;

type Props = { current: string; title: string; intro: string; children: ReactNode };

export function PricingPageFrame({ current, title, intro, children }: Props) {
  return (
    <FounderPage
      className="pricing-admin"
      intro={intro}
      tabs={pricingSections.map((section) => ({ ...section, current: section.href === current }))}
      tabsLabel="Pricing sections"
      title={title}
    >
      {children}
    </FounderPage>
  );
}
