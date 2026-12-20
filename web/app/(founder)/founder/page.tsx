// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-05
// Constitutional basis: C-023, C-049, C-059, C-063

import { FounderOverviewPage } from '@/components/founder/FounderOverviewPage';
import { requireFounderPage } from '@/lib/api/founder-server';
import { loadFounderOverview } from '@/lib/founder-overview-server';

export const dynamic = 'force-dynamic';

export default async function FounderHomePage() {
  const { accessToken } = await requireFounderPage();
  return <FounderOverviewPage overview={await loadFounderOverview(accessToken)} />;
}
