// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S12 (R08-04); forwards WC-231 LearningLedgerOwnerController GET export
// Constitutional basis: C-001, C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

// Forwards the one existing export route. The Business Platform decides the activation flag (404 owner_evidence_not_enabled)
// and participation (404 relationship_not_accessible); the status and code are relayed unchanged so the page can tell them apart.
async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  if (!isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return NextResponse.json({ code: 'ORIGIN_DENIED' }, { status: 403, headers: noStore });
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ code: 'LEARNING_SIGN_IN_REQUIRED' }, { status: 401, headers: noStore });
  const { relationshipId } = await params;
  if (!uuidPattern.test(relationshipId))
    return NextResponse.json({ code: 'relationship_not_accessible' }, { status: 404, headers: noStore });
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/learning-ledger/export`,
      { headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` }, cache: 'no-store' }
    );
  } catch (error) {
    logServerFailure('web.learning_ledger.export.request_failed', error);
    return NextResponse.json({ code: 'LEARNING_UNAVAILABLE' }, { status: 503, headers: noStore });
  }
  const payload = await readServerResponse(upstream, 'web.learning_ledger.export.response_invalid', {
    code: 'LEARNING_UNAVAILABLE',
  });
  return NextResponse.json(payload ?? {}, { status: upstream.status, headers: noStore });
}

export const GET = withServerFailureBoundary(
  'web.relationships.relationshipid.learning_ledger.export.get_failed',
  GETHandler
);
