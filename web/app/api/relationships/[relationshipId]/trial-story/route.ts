// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7; ai-native-trial-end-hire-and-handoff-build-pack.md §6.3 (WC220-R032)
// Constitutional basis: C-001, C-059, C-101

import { readTrialJson } from '@/lib/api/native-trial';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { type NextRequest, NextResponse } from 'next/server';

// "What we did together": built by the Business Platform from stored records; every line carries its evidence reference.
async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { relationshipId } = await params;
  const answer = await readTrialJson(relationshipId, accessToken, 'trial-story');
  if (!answer) return NextResponse.json({ title: 'The story is unavailable.' }, { status: 404 });
  return NextResponse.json(answer, { headers: { 'Cache-Control': 'no-store' } });
}

export const GET = withServerFailureBoundary('web.relationships.relationshipid.trial.story.get_failed', GETHandler);
