// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R060)
// Constitutional basis: C-001, C-059, C-101

import { withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { getWorkspaceOutputs } from '@/lib/api/native-outputs';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { type NextRequest, NextResponse } from 'next/server';

// The browser re-reads the outputs and the tab facts here after a stream event; the Business Platform decides everything.
async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { relationshipId } = await params;
  const outputs = await getWorkspaceOutputs(relationshipId, accessToken);
  if (!outputs) return NextResponse.json({ title: 'The outputs are unavailable.' }, { status: 404 });
  return NextResponse.json(outputs, { headers: { 'Cache-Control': 'no-store' } });
}

export const GET = withServerFailureBoundary(
  'web.relationships.relationshipid.workspace.outputs.get_failed',
  GETHandler
);
