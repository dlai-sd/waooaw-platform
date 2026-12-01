// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
// Constitutional basis: C-023, C-026, C-059, C-063

import { logServerFailure } from '@/lib/server-failure';
import { type BillingOverview, isBillingOverview } from './billing-types';

export type BillingOverviewResult =
  | { kind: 'ok'; overview: BillingOverview }
  | { kind: 'registration-required' }
  | { kind: 'unavailable' };

/** The customer's own billing as the Business Platform reports it; any failure is "unavailable", never an empty page. */
export async function getBillingOverview(accessToken: string): Promise<BillingOverviewResult> {
  try {
    const response = await fetch(
      `${process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001'}/api/v1/customer/billing`,
      {
        headers: { Authorization: `Bearer ${accessToken}`, Accept: 'application/json' },
        cache: 'no-store',
      }
    );
    if (response.status === 403) return { kind: 'registration-required' };
    if (!response.ok) return { kind: 'unavailable' };
    const overview: unknown = await response.json();
    return isBillingOverview(overview) ? { kind: 'ok', overview } : { kind: 'unavailable' };
  } catch (error) {
    logServerFailure('web.billing.overview.unavailable', error);
    return { kind: 'unavailable' };
  }
}
