// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.4
// Constitutional basis: C-009, C-049, C-059, C-063, C-065

import { proxyFounderThresholds } from '@/lib/founder-quality-thresholds-server';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { type NextRequest, NextResponse } from 'next/server';

type RouteContext = { params: Promise<{ path?: string[] }> };

const noStore = { 'Cache-Control': 'no-store' } as const;

async function handle(request: NextRequest, { params }: RouteContext) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) {
    return NextResponse.json(
      { code: 'FOUNDER_QUALITY_THRESHOLDS_SIGN_IN_REQUIRED', title: 'Secure sign in is required.' },
      { status: 401, headers: noStore }
    );
  }
  if (request.method !== 'GET' && !isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin)) {
    return NextResponse.json(
      { code: 'FOUNDER_QUALITY_THRESHOLDS_ORIGIN_DENIED', title: 'Request origin is not allowed.' },
      { status: 403, headers: noStore }
    );
  }
  const { path } = await params;
  return proxyFounderThresholds(request, accessToken, path ?? []);
}

export const GET = withServerFailureBoundary('web.founder_quality_thresholds.get_failed', handle);
export const POST = withServerFailureBoundary('web.founder_quality_thresholds.post_failed', handle);
export const PUT = withServerFailureBoundary('web.founder_quality_thresholds.put_failed', handle);
export const DELETE = withServerFailureBoundary('web.founder_quality_thresholds.delete_failed', handle);
