// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6)
// Constitutional basis: C-001, C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { proxyOwnerMemory } from '@/lib/api/owner-memory-proxy';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

type RouteContext = { params: Promise<{ relationshipId: string; path?: string[] }> };

const noStore = { 'Cache-Control': 'no-store' } as const;

async function handle(request: NextRequest, { params }: RouteContext) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken)
    return NextResponse.json({ code: 'OWNER_MEMORY_SIGN_IN_REQUIRED' }, { status: 401, headers: noStore });
  if (request.method !== 'GET' && !isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return NextResponse.json({ code: 'OWNER_MEMORY_REQUEST_INVALID' }, { status: 403, headers: noStore });
  const { relationshipId, path } = await params;
  return proxyOwnerMemory(request, accessToken, relationshipId, path ?? []);
}

export const GET = withServerFailureBoundary('web.relationships.relationshipid.owner_memory.get_failed', handle);
export const POST = withServerFailureBoundary('web.relationships.relationshipid.owner_memory.post_failed', handle);
