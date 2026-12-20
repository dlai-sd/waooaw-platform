// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012, WC186-R013, WC186-R015
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-07
// Constitutional basis: C-007, C-023, C-049, C-059, C-063, C-088

import { DiscrepancyList } from '@/components/admin/money/DiscrepancyList';
import { FounderAlerts } from '@/components/admin/money/FounderAlerts';
import { GoLiveChecklist } from '@/components/admin/money/GoLiveChecklist';
import { RefundTable, TaxDocumentTable } from '@/components/admin/money/MoneyTables';
import { RealMoneySwitch } from '@/components/admin/money/RealMoneySwitch';
import { SalesAndMoneyFrame } from '@/components/admin/money/SalesAndMoneyFrame';
import type { MoneyDiscrepancy, MoneyOverview, TaxDocument } from '@/lib/api/founder';
import { founderRead, loadFounderAlerts, requireFounderPage } from '@/lib/api/founder-server';

export const dynamic = 'force-dynamic';

export default async function MoneyTabPage() {
  const { accessToken } = await requireFounderPage();
  const [overview, discrepancies, documents, alerts] = await Promise.all([
    founderRead<MoneyOverview>(accessToken, 'money'),
    founderRead<{ discrepancies: MoneyDiscrepancy[] }>(accessToken, 'money/discrepancies'),
    founderRead<{ documents: TaxDocument[] }>(accessToken, 'money/tax-documents?limit=50'),
    loadFounderAlerts(accessToken),
  ]);
  return (
    <SalesAndMoneyFrame
      current="money"
      intro="Tax documents, refunds, the real-money switch, and anything that stops new charges."
    >
      <FounderAlerts alerts={alerts} />
      {overview.ok ? (
        <>
          <DiscrepancyList
            chargesBlocked={overview.data.chargeBlockedByDiscrepancy}
            discrepancies={discrepancies.ok ? discrepancies.data.discrepancies : []}
          />
          <RealMoneySwitch gate={overview.data.gate} />
          <GoLiveChecklist
            cleanDays={overview.data.goLive.cleanReconciliationDays}
            demoRuns={overview.data.goLive.demoHireRuns}
            items={overview.data.goLive.checklist}
          />
          <RefundTable refunds={overview.data.refundRequests} />
        </>
      ) : (
        <p className="workbench-message workbench-message-error" role="alert">
          <strong>Error:</strong> The billing service could not be reached, so the money position cannot be shown. Try
          again shortly.
        </p>
      )}
      {documents.ok ? (
        <TaxDocumentTable documents={documents.data.documents} />
      ) : (
        <p className="workbench-hint">Tax documents could not be read just now.</p>
      )}
    </SalesAndMoneyFrame>
  );
}
