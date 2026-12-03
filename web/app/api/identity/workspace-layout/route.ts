// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R005, R006, R009, R017
// Constitutional basis: C-026 (Tenant Isolation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { type NextRequest, NextResponse } from 'next/server';
import { identityProblem, replaceConversationWidthPercent } from '@/lib/api/identity';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { readRequestJson, withServerFailureBoundary } from '@/lib/server-failure-boundary';

const headers = { 'Cache-Control': 'no-store' };
const reply = (status: number, title: string) => NextResponse.json({ title }, { status, headers });

async function PUTHandler(request: NextRequest) {
  if (!isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return reply(403, 'Workspace layout request is not allowed.');
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return reply(401, 'Secure sign in is required.');
  const body = await readRequestJson(request);
  const percent =
    body !== null && typeof body === 'object' && 'conversationWidthPercent' in body
      ? body.conversationWidthPercent
      : undefined;
  if (typeof percent !== 'number' || !Number.isInteger(percent) || percent < 35 || percent > 75)
    return reply(400, 'Conversation width must be a whole percent from 35 to 75.');
  try {
    const saved = await replaceConversationWidthPercent(accessToken, percent);
    return NextResponse.json({ conversationWidthPercent: saved.conversationWidthPercent }, { headers });
  } catch (error) {
    const problem = await identityProblem(error);
    return NextResponse.json(problem.body, { status: problem.status, headers });
  }
}

export const PUT = withServerFailureBoundary('web.identity.workspace_layout.put_failed', PUTHandler);
