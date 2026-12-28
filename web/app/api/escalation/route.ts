import { logServerFailure } from '@/lib/server-failure';
import { withServerFailureBoundary, readRequestJson } from '@/lib/server-failure-boundary';
import { type NextRequest, NextResponse } from 'next/server';
import { accessTokenFromRequest } from '@/lib/server-auth';

// The customer's explicit request for help. It relays one structured action to Business Platform, which checks that the caller is a participant of the relationship and raises the
// existing alert; nothing here reads or interprets free text.
async function POSTHandler(request: NextRequest) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ error: 'UNAUTHENTICATED' }, { status: 401 });

  const body = (await readRequestJson(request)) as { relationshipId?: string };
  if (!body.relationshipId) return NextResponse.json({ error: 'NO_RELATIONSHIP' }, { status: 409 });

  const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
  try {
    const response = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(body.relationshipId)}/escalation`,
      { method: 'POST', headers: { Authorization: `Bearer ${accessToken}` } }
    );
    let payload: unknown;
    try {
      payload = await response.json();
    } catch (error) {
      logServerFailure('web.escalation.response_unreadable', error);
      payload = { error: 'ESCALATION_RESPONSE_UNREADABLE' };
    }
    return NextResponse.json(payload, { status: response.status });
  } catch (error) {
    logServerFailure('web.escalation.request_failed', error);
    return NextResponse.json({ error: 'ESCALATION_RESPONSE_UNREADABLE' }, { status: 503 });
  }
}

export const POST = withServerFailureBoundary('web.escalation.post_failed', POSTHandler);
