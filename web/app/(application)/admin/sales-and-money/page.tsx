// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R013
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-07
// Constitutional basis: C-023, C-049, C-059, C-063, C-088

import { FounderAlerts } from '@/components/admin/money/FounderAlerts';
import { SalesAndMoneyFrame } from '@/components/admin/money/SalesAndMoneyFrame';
import { SalesTable } from '@/components/admin/sales/SalesTable';
import { FounderTable } from '@/components/founder/page-template';
import type { FounderHire } from '@/lib/api/founder';
import { founderRead, loadFounderAlerts, requireFounderPage } from '@/lib/api/founder-server';

export const dynamic = 'force-dynamic';

export default async function SalesAndMoneyPage() {
  const { accessToken } = await requireFounderPage();
  const [sales, alerts] = await Promise.all([
    founderRead<{ hires: FounderHire[] }>(accessToken, 'sales?limit=200'),
    loadFounderAlerts(accessToken),
  ]);
  return (
    <SalesAndMoneyFrame
      current="sales"
      intro="Every hire with its customer, plan, price, payment, renewal and agent. Open one to see its invoices and what happened to it."
    >
      <FounderAlerts alerts={alerts} />
      {sales.ok ? (
        <section aria-label="Hires" className="workbench-section">
          <h2>Hires</h2>
          <FounderTable label="Hires table">
            <SalesTable hires={sales.data.hires} />
          </FounderTable>
        </section>
      ) : (
        <p className="workbench-message workbench-message-error" role="alert">
          <strong>Error:</strong> The billing service could not be reached, so hires cannot be shown. Try again shortly.
        </p>
      )}
    </SalesAndMoneyFrame>
  );
}
