// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R004
// Constitutional basis: C-026, C-059, C-063, C-083

import { completeYouTubeCallback } from '@/lib/provider-connections-server';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';
import type { NextRequest } from 'next/server';

// The public redirect URI registered in the Google OAuth client: /api/provider-connections/youtube/callback
async function handle(request: NextRequest) {
  return completeYouTubeCallback(request, await accessTokenFromRequest(request));
}

export const GET = withServerFailureBoundary('web.provider_connections.youtube_callback_get_failed', handle);
