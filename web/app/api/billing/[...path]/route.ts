// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006, WC186-R008
// Constitutional basis: C-023, C-026, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { proxyBilling } from '@/lib/api/billing-proxy';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

const noStore = { 'Cache-Control': 'no-store' } as const;

// The Business Platform decides who may see or change a Hire; this route forwards only the listed billing calls.
async function handle(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken)
    return NextResponse.json(
      { code: 'SIGN_IN_REQUIRED', title: 'Secure sign in is required.' },
      { status: 401, headers: noStore }
    );
  if (request.method !== 'GET' && !isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return NextResponse.json(
      { code: 'ORIGIN_DENIED', title: 'Request origin is not allowed.' },
      { status: 403, headers: noStore }
    );
  const { path } = await params;
  return proxyBilling(request, accessToken, path);
}

export const GET = withServerFailureBoundary('web.billing.get_failed', handle);
export const POST = withServerFailureBoundary('web.billing.post_failed', handle);
export const PUT = withServerFailureBoundary('web.billing.put_failed', handle);
