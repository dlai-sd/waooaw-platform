// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-05
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-11
// Constitutional basis: C-023, C-059, C-063, C-088

import { ExportImport } from '@/components/admin/pricing/ExportImport';
import { LiveMarginBanner } from '@/components/admin/pricing/LiveMarginBanner';
import { PricingPageFrame } from '@/components/admin/pricing/PricingPageFrame';
import { SafetyControls } from '@/components/admin/pricing/SafetyControls';
import { WaitingForYou } from '@/components/admin/pricing/WaitingForYou';
import { loadFounderAlerts } from '@/lib/api/founder-server';
import { loadVersions, requirePricingPage, responseStatus, wireShape } from '@/lib/pricing-admin-pages';
import { pricingApis } from '@/lib/pricing-admin-server';
import { logServerFailure } from '@/lib/server-failure';
import type { LiveMargin } from '@/lib/pricing-admin-types';

type MarginLoad = { margin: LiveMargin | null; status: number | null };

async function loadLiveMargin(accessToken: string): Promise<MarginLoad> {
  try {
    return {
      margin: wireShape<LiveMargin>(await pricingApis(accessToken).reports.getPricingLiveMargin()),
      status: null,
    };
  } catch (error) {
    logServerFailure('web.admin.pricing.live_margin_failed', error);
    return { margin: null, status: responseStatus(error) };
  }
}

export default async function PricingOverviewPage() {
  const { accessToken, isFounder } = await requirePricingPage();
  const [{ margin, status }, packages, grants, waiting] = await Promise.all([
    loadLiveMargin(accessToken),
    loadVersions(accessToken, 'PACKAGE'),
    loadVersions(accessToken, 'GRANT'),
    // Reading the feed is also what raises the alert, once, for each newly submitted version.
    isFounder ? loadFounderAlerts(accessToken) : Promise.resolve(undefined),
  ]);
  // Status comes first; the safety forms and the export and import sit behind one Actions area.
  return (
    <PricingPageFrame
      current="/admin/pricing"
      intro="Rates, packages, grants, budgets and coupons are versioned. Administrators draft; only the Founder authorizes."
      title="Pricing"
    >
      {waiting === undefined ? null : <WaitingForYou alerts={waiting} />}
      <LiveMarginBanner margin={margin} status={status} />
      <details className="founder-actions">
        <summary>Actions</summary>
        <SafetyControls
          grants={(grants ?? []).filter((version) => version.state === 'EFFECTIVE')}
          packages={(packages ?? []).filter((version) => version.state === 'EFFECTIVE')}
        />
        <ExportImport />
      </details>
    </PricingPageFrame>
  );
}
