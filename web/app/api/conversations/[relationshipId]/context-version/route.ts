// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05 (WC232-R005)
// Constitutional basis: C-023, C-026, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { logServerFailure } from '@/lib/server-failure';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

const problem = (status: number, code: string, title: string) =>
  NextResponse.json({ code, title, status }, { status, headers: noStore });

// The version a contribution must quote is the employment workspace's own version (the neutral route checks it with
// IsCurrentContextVersionAsync). This reads it from the existing workspace/employment route and relays nothing else.
async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return problem(401, 'CONVERSATION_SESSION_REQUIRED', 'Secure sign in is required.');
  const { relationshipId } = await params;
  if (!uuidPattern.test(relationshipId)) return problem(400, 'CONVERSATION_REQUEST_INVALID', 'Request is invalid.');
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/workspace/employment`,
      { headers: { Authorization: `Bearer ${accessToken}` }, cache: 'no-store' }
    );
  } catch (error) {
    logServerFailure('web.conversations.context_version.request_failed', error);
    return problem(503, 'CONVERSATION_UNAVAILABLE', 'The conversation is unavailable.');
  }
  if (!upstream.ok) return problem(upstream.status, 'CONVERSATION_CONTEXT_UNAVAILABLE', 'The context is unavailable.');
  let workspace: { workspaceVersion?: unknown } | null = null;
  try {
    workspace = (await upstream.json()) as { workspaceVersion?: unknown } | null;
  } catch (error) {
    logServerFailure('web.conversations.context_version.read_failed', error);
  }
  const version = typeof workspace?.workspaceVersion === 'string' ? workspace.workspaceVersion : '';
  if (!version) return problem(503, 'CONVERSATION_CONTEXT_UNAVAILABLE', 'The context is unavailable.');
  return NextResponse.json({ contextVersion: version }, { headers: noStore });
}

export const GET = withServerFailureBoundary('web.conversations.context_version.get_failed', GETHandler);
