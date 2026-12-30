// Implements: work-contracts/WC-232-native-ai-customer-experience.md §5A (S04 induction continuity)
// Constitutional basis: C-001, C-059, C-101

import { readTrialJson } from '@/lib/api/native-trial';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { type NextRequest, NextResponse } from 'next/server';

// What a hire carries over from its trial, as the Business Platform reads it from its own link and carry-over records (references only).
async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { relationshipId } = await params;
  const answer = await readTrialJson(relationshipId, accessToken, 'trial-hire-continuity');
  if (!answer) return NextResponse.json({ title: 'The trial continuity is unavailable.' }, { status: 404 });
  return NextResponse.json(answer, { headers: { 'Cache-Control': 'no-store' } });
}

export const GET = withServerFailureBoundary(
  'web.relationships.relationshipid.trial.hire.continuity.get_failed',
  GETHandler
);
