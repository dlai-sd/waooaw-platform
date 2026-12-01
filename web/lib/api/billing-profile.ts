import 'server-only';

// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R003
// Constitutional basis: C-023, C-026, C-059, C-088

import { isBillingProfileComplete, isBillingProfileResponse } from '@/lib/api/billing-types';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';

export type BillingProfileState = 'complete' | 'missing' | 'unavailable';

/** Whether the signed-in customer has the legal name and state a tax invoice needs; asked before a payment is opened. */
export async function readBillingProfileState(
  accessToken: string,
  correlationId: string
): Promise<BillingProfileState> {
  try {
    const response = await fetch(`${businessPlatformUrl}/api/v1/customer/billing/profile`, {
      headers: {
        Accept: 'application/json',
        Authorization: `Bearer ${accessToken}`,
        'X-Correlation-ID': correlationId,
      },
      cache: 'no-store',
    });
    const body = await readServerResponse(response, 'web.billing.profile.response_invalid', null);
    if (!response.ok || !isBillingProfileResponse(body)) return 'unavailable';
    return isBillingProfileComplete(body.profile) ? 'complete' : 'missing';
  } catch (error) {
    logServerFailure('web.billing.profile_check_failed', error);
    return 'unavailable';
  }
}
