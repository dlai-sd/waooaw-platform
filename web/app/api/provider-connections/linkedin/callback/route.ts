// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R004, WC199-R014
// Constitutional basis: C-026, C-059, C-063, C-083

import type { NextRequest } from 'next/server';
import { completeLinkedInCallback } from '@/lib/provider-connections-server';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

// The public redirect URI registered in the LinkedIn app: /api/provider-connections/linkedin/callback
async function handle(request: NextRequest) {
  return completeLinkedInCallback(request, await accessTokenFromRequest(request));
}

export const GET = withServerFailureBoundary('web.provider_connections.linkedin_callback_get_failed', handle);
