// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.4 (WC220-R033)
// Constitutional basis: C-001, C-059, C-101

import { readTrialJson } from '@/lib/api/native-trial';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { type NextRequest, NextResponse } from 'next/server';

// The hire start date as billing recorded it from the payment provider's confirmation.
async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { relationshipId } = await params;
  const answer = await readTrialJson(relationshipId, accessToken, 'hire-start');
  if (!answer) return NextResponse.json({ title: 'The hire start is unavailable.' }, { status: 404 });
  return NextResponse.json(answer, { headers: { 'Cache-Control': 'no-store' } });
}

export const GET = withServerFailureBoundary('web.relationships.relationshipid.hire.start.get_failed', GETHandler);
