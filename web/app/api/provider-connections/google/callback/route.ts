// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import type { NextRequest } from 'next/server';
import { completeGoogleCallback } from '@/lib/provider-connections-server';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

// The public redirect URI registered in the Google OAuth client for our own Google page: /api/provider-connections/google/callback
async function handle(request: NextRequest) {
  return completeGoogleCallback(request, await accessTokenFromRequest(request));
}

export const GET = withServerFailureBoundary('web.provider_connections.google_callback_get_failed', handle);
