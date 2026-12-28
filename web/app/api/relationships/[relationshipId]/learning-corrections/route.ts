// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009
// Constitutional basis: C-001, C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const relationshipPattern = /^[A-Za-z0-9_-]{1,64}$/;

// One read-only route: the corrections to figures the owner was shown. The Business Platform checks that the caller is a participant of the relationship.
async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken)
    return NextResponse.json({ code: 'CORRECTIONS_SIGN_IN_REQUIRED' }, { status: 401, headers: noStore });
  const { relationshipId } = await params;
  if (!relationshipPattern.test(relationshipId))
    return NextResponse.json({ code: 'CORRECTIONS_NOT_FOUND' }, { status: 404, headers: noStore });
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${relationshipId}/learning-ledger/corrections`,
      { headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` }, cache: 'no-store' }
    );
  } catch (error) {
    logServerFailure('web.learning_corrections.request_failed', error);
    return NextResponse.json({ code: 'CORRECTIONS_UNAVAILABLE' }, { status: 503, headers: noStore });
  }
  const payload = await readServerResponse(upstream, 'web.learning_corrections.response_invalid', {
    code: 'CORRECTIONS_UNAVAILABLE',
  });
  if (upstream.status < 400) return NextResponse.json(payload ?? {}, { status: upstream.status, headers: noStore });
  return NextResponse.json(
    { code: 'CORRECTIONS_UNAVAILABLE', status: upstream.status },
    { status: upstream.status, headers: noStore }
  );
}

export const GET = withServerFailureBoundary(
  'web.relationships.relationshipid.learning_corrections.get_failed',
  GETHandler
);
