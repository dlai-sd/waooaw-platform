// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-07
// Constitutional basis: C-023, C-049, C-059, C-063

import { FounderPage } from '@/components/founder/page-template';
import { SALES_AND_MONEY_HREF } from '@/lib/navigation-model';
import type { ReactNode } from 'react';

type Props = { current: 'sales' | 'money'; intro: string; title?: string; children: ReactNode };

// Sales and Money are one page with two tabs. The tabs are separate addresses, so a sign-in that comes back from a
// Founder confirmation returns to the tab that asked for it.
export function SalesAndMoneyFrame({ current, intro, title = 'Sales and money', children }: Props) {
  return (
    <FounderPage
      className="pricing-admin"
      intro={intro}
      tabs={[
        { href: SALES_AND_MONEY_HREF, label: 'Sales', current: current === 'sales' },
        { href: `${SALES_AND_MONEY_HREF}/money`, label: 'Money', current: current === 'money' },
      ]}
      tabsLabel="Sales and money sections"
      title={title}
    >
      {children}
    </FounderPage>
  );
}
