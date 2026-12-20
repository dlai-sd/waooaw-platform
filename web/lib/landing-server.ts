import 'server-only';

// Implements: work-contracts/WC-221-ai-native-trial-recovery.md S-01, F-12
// Constitutional basis: C-009, C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { CUSTOMER_HOME_HREF, landingFor } from '@/lib/navigation-model';
import { resolvePlatformAccess } from '@/lib/platform-access-server';

const VISITOR_HOME_HREF = '/marketplace';

// Where a signed-in person goes when they did not ask for a particular page. The Business Platform decides who is the
// Founder or staff; a person who asked for a specific page always gets that page.
export async function landingTarget(
  accessToken: string,
  options: { registeredCustomer: boolean; requested?: string }
): Promise<string> {
  const { registeredCustomer, requested } = options;
  if (registeredCustomer && requested !== undefined && requested !== CUSTOMER_HOME_HREF) return requested;
  const landing = landingFor(await resolvePlatformAccess(accessToken), { registeredCustomer });
  if (landing !== CUSTOMER_HOME_HREF) return landing;
  return registeredCustomer ? CUSTOMER_HOME_HREF : VISITOR_HOME_HREF;
}
