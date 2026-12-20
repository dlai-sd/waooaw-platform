import 'server-only';

// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-05, S-04
// Constitutional basis: C-023, C-049 (Honest Limitation), C-059, C-063

import { founderRead, loadFounderAlerts } from '@/lib/api/founder-server';
import {
  type FounderOverview,
  type OperationsCounts,
  countRecentSwitchChanges,
  readAlertCounts,
  readOperationsCounts,
  readPendingRequests,
  readTrials,
} from '@/lib/founder-overview';
import { logServerFailure } from '@/lib/server-failure';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';

// One read of an existing Business Platform route; null when it could not be read.
async function readJson(accessToken: string, path: string): Promise<unknown> {
  try {
    const response = await fetch(`${businessPlatformUrl}${path}`, {
      headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` },
      cache: 'no-store',
    });
    return response.ok ? await response.json() : null;
  } catch (error) {
    logServerFailure('web.founder.overview_read_failed', error);
    return null;
  }
}

export async function loadOperationsCounts(accessToken: string): Promise<OperationsCounts | null> {
  return readOperationsCounts(await readJson(accessToken, '/api/v1/operations/overview'));
}

// What the Founder's own alerts read: the Founder sees every source, a staff account only the platform's operations.
export async function loadFounderAlertData(accessToken: string, founder: boolean): Promise<Partial<FounderOverview>> {
  if (!founder) return { operations: await loadOperationsCounts(accessToken) };
  const [requests, operations, alerts] = await Promise.all([
    readJson(accessToken, '/api/v1/platform/access-requests?status=PENDING'),
    loadOperationsCounts(accessToken),
    loadFounderAlerts(accessToken),
  ]);
  return { staffRequests: readPendingRequests(requests), operations, ...readAlertCounts(alerts) };
}

// Everything the Founder home shows, from the loaders the other Founder pages already use.
export async function loadFounderOverview(accessToken: string, now = new Date()): Promise<FounderOverview> {
  const [requests, operations, alerts, trials, switches] = await Promise.all([
    readJson(accessToken, '/api/v1/platform/access-requests?status=PENDING'),
    loadOperationsCounts(accessToken),
    // Reading the feed is also what raises the money alerts, once each.
    loadFounderAlerts(accessToken),
    founderRead<unknown>(accessToken, 'trial-economics'),
    founderRead<unknown>(accessToken, 'switches'),
  ]);
  const { moneyAlerts, pricingWaiting } = readAlertCounts(alerts);
  return {
    staffRequests: readPendingRequests(requests),
    operations,
    moneyAlerts,
    pricingWaiting,
    trials: trials.ok ? readTrials(trials.data) : null,
    switchesChanged: switches.ok ? countRecentSwitchChanges(switches.data, now) : null,
  };
}
