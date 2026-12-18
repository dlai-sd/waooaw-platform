import 'server-only';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import { type CardPackage, parsePackages } from '@/lib/native-conversation/packages';
import { logServerFailure } from '@/lib/server-failure';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';

// The packages the billing owner has put on sale, exactly as the delivered marketplace route lists them (names, prices,
// components). A failure answers nothing: the card then says the packages are not set up, and shows no number of its own.
export async function listAgentPackages(
  accessToken: string,
  agentType: string,
  agentVersion: string
): Promise<CardPackage[]> {
  try {
    const response = await fetch(
      `${businessPlatformUrl}/api/v1/marketplace/agents/${encodeURIComponent(agentType)}/versions/${encodeURIComponent(agentVersion)}/packages`,
      { headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` }, cache: 'no-store' }
    );
    if (!response.ok) return [];
    return parsePackages(await response.json());
  } catch (error) {
    logServerFailure('web.api.native_packages.failed', error);
    return [];
  }
}
