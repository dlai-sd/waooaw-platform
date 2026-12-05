// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R002
// Constitutional basis: C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { proxyModelAdmin } from '@/lib/model-admin-server';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

type RouteContext = { params: Promise<{ path?: string[] }> };

const noStore = { 'Cache-Control': 'no-store' } as const;

async function handle(request: NextRequest, { params }: RouteContext) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) {
    return NextResponse.json(
      { code: 'MODEL_FORBIDDEN', title: 'Secure sign in is required.' },
      { status: 401, headers: noStore }
    );
  }
  if (request.method !== 'GET' && !isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin)) {
    return NextResponse.json(
      { code: 'MODEL_FORBIDDEN', title: 'Request origin is not allowed.' },
      { status: 403, headers: noStore }
    );
  }
  const { path } = await params;
  return proxyModelAdmin(request, accessToken, path ?? []);
}

export const GET = withServerFailureBoundary('web.admin.models.get_failed', handle);
export const POST = withServerFailureBoundary('web.admin.models.post_failed', handle);
export const PATCH = withServerFailureBoundary('web.admin.models.patch_failed', handle);
export const DELETE = withServerFailureBoundary('web.admin.models.delete_failed', handle);
