// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S01 (WC232-R005)
// Constitutional basis: C-023, C-026, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { supportedLocales } from '@/lib/preferences';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { readRequestJson, withServerFailureBoundary } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
// The only fields the neutral route accepts. A skill is never one of them: the server resolves it.
const allowedFields = new Set([
  'schemaVersion',
  'contributionKind',
  'text',
  'acceptedVoiceContributionReference',
  'contextHint',
  'contextVersion',
  'expectedSourceVersion',
  'payloadDigest',
]);

const problem = (status: number, code: string, title: string) =>
  NextResponse.json({ code, title, status }, { status, headers: noStore });

// Forwards one contribution to the channel-neutral route with the caller's Idempotency-Key. The Business Platform decides
// stop (423), stale context and skill selection (409), and access (404); this route relays them with their codes.
async function POSTHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  if (!isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return problem(403, 'ORIGIN_DENIED', 'Request origin is not allowed.');
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return problem(401, 'CONVERSATION_SESSION_REQUIRED', 'Secure sign in is required.');
  const { relationshipId } = await params;
  const idempotencyKey = request.headers.get('Idempotency-Key') ?? '';
  const locale = (request.headers.get('X-Customer-Locale') ?? '').trim();
  const forwardedLocale =
    /^[a-z]{2}-IN$/.test(locale) && (supportedLocales as readonly string[]).includes(locale.slice(0, 2));
  const body = await readRequestJson(request).catch(() => null);
  const fields = body !== null && typeof body === 'object' && !Array.isArray(body) ? Object.keys(body) : null;
  if (
    !uuidPattern.test(relationshipId) ||
    !uuidPattern.test(idempotencyKey) ||
    fields === null ||
    fields.some((field) => !allowedFields.has(field))
  )
    return problem(400, 'CONVERSATION_REQUEST_INVALID', 'Request is invalid.');
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/conversation/contributions`,
      {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${accessToken}`,
          'Content-Type': 'application/json',
          'Idempotency-Key': idempotencyKey,
          ...(forwardedLocale ? { 'X-Customer-Locale': locale } : {}),
        },
        body: JSON.stringify(body),
        cache: 'no-store',
      }
    );
  } catch (error) {
    logServerFailure('web.conversations.contributions.request_failed', error);
    return problem(503, 'CONVERSATION_UNAVAILABLE', 'The conversation is unavailable.');
  }
  const result = await readServerResponse(upstream, 'web.conversations.contributions.response_invalid', {
    code: 'CONVERSATION_UNAVAILABLE',
    title: 'The conversation is unavailable.',
  });
  return NextResponse.json(result, { status: upstream.status, headers: noStore });
}

export const POST = withServerFailureBoundary('web.conversations.contributions.post_failed', POSTHandler);
