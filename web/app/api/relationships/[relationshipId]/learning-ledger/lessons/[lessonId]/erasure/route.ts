// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S12 (R08-03, P04-A03-02); forwards WC-231 LearningLedgerOwnerController POST lessons/{lessonId}/erasure
// Constitutional basis: C-001, C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const lessonPattern = /^[A-Za-z0-9_.:-]{1,128}$/;

// Selective erasure of one lesson's text through the existing flagged route. Nothing is added: no body, no extra
// authentication step, no whole-relationship deletion. The upstream status and code (404 owner_evidence_not_enabled,
// 404 relationship_not_accessible, 404 lesson_not_found, 409 lesson_text_not_erasable) are relayed unchanged.
async function POSTHandler(
  request: NextRequest,
  { params }: { params: Promise<{ relationshipId: string; lessonId: string }> }
) {
  if (!isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return NextResponse.json({ code: 'ORIGIN_DENIED' }, { status: 403, headers: noStore });
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ code: 'LEARNING_SIGN_IN_REQUIRED' }, { status: 401, headers: noStore });
  const { relationshipId, lessonId } = await params;
  if (!uuidPattern.test(relationshipId) || !lessonPattern.test(lessonId))
    return NextResponse.json({ code: 'LEARNING_REQUEST_INVALID' }, { status: 400, headers: noStore });
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/learning-ledger/lessons/${encodeURIComponent(lessonId)}/erasure`,
      {
        method: 'POST',
        headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` },
        cache: 'no-store',
      }
    );
  } catch (error) {
    logServerFailure('web.learning_ledger.erasure.request_failed', error);
    return NextResponse.json({ code: 'LEARNING_UNAVAILABLE' }, { status: 503, headers: noStore });
  }
  const payload = await readServerResponse(upstream, 'web.learning_ledger.erasure.response_invalid', {
    code: 'LEARNING_UNAVAILABLE',
  });
  return NextResponse.json(payload ?? {}, { status: upstream.status, headers: noStore });
}

export const POST = withServerFailureBoundary(
  'web.relationships.relationshipid.learning_ledger.lessons.erasure.post_failed',
  POSTHandler
);
