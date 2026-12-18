// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.6 (WC220-R034, WC220-R057)
// Constitutional basis: C-001, C-023, C-059, C-101

import { confirmHirePlan } from '@/lib/api/native-trial';
import { readRequestJson, withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { type NextRequest, NextResponse } from 'next/server';

const digestPattern = /^[A-Za-z0-9:_.+/=-]{8,200}$/;

// The owner's confirmation turn, after payment. Only the exact phrase and a digest of the right shape are forwarded; the
// Business Platform checks the digest against the plan it holds and moves the goal from PROPOSED to CONFIRMED, or says why not.
async function POSTHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { relationshipId } = await params;
  const body = (await readRequestJson(request)) as { planDigest?: unknown; confirmation?: unknown } | null;
  if (
    !body ||
    typeof body.planDigest !== 'string' ||
    !digestPattern.test(body.planDigest) ||
    body.confirmation !== 'CONFIRM_PLAN'
  ) {
    return NextResponse.json({ title: 'The confirmation is invalid.' }, { status: 400 });
  }
  const answer = await confirmHirePlan(relationshipId, accessToken, body.planDigest);
  return NextResponse.json(answer.body, { status: answer.status, headers: { 'Cache-Control': 'no-store' } });
}

export const POST = withServerFailureBoundary(
  'web.relationships.relationshipid.hire.plan.confirm.post_failed',
  POSTHandler
);
