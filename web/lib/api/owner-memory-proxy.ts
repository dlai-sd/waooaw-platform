import 'server-only';

// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6)
// Constitutional basis: C-001, C-023, C-059, C-063

import { NextResponse, type NextRequest } from 'next/server';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { readRequestJson } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
// One path segment of safe characters; the Business Platform's own route accepts only a relationship it knows.
const relationshipPattern = /^[A-Za-z0-9_-]{1,64}$/;
const maximumBodyLength = 4_096;

// The three owner-memory routes; nothing else is proxied.
export function ownerMemoryRouteAllowed(method: string, segments: readonly string[]): boolean {
  const path = segments.join('/');
  return (method === 'GET' && path === '') || (method === 'POST' && /^(corrections|retractions)$/.test(path));
}

function problem(status: number, code: string, correlationId: string) {
  return NextResponse.json({ code, status, correlationId }, { status, headers: { ...noStore } });
}

export async function proxyOwnerMemory(
  request: NextRequest,
  accessToken: string,
  relationshipId: string,
  segments: readonly string[]
): Promise<Response> {
  const correlationId = crypto.randomUUID();
  const method = request.method.toUpperCase();
  if (!relationshipPattern.test(relationshipId) || !ownerMemoryRouteAllowed(method, segments))
    return problem(404, 'OWNER_MEMORY_NOT_FOUND', correlationId);
  const headers: Record<string, string> = {
    Accept: 'application/json',
    Authorization: `Bearer ${accessToken}`,
    'X-Correlation-ID': correlationId,
  };
  let body: string | undefined;
  if (method === 'POST') {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(await readRequestJson(request));
    if (body.length > maximumBodyLength) return problem(400, 'OWNER_MEMORY_REQUEST_INVALID', correlationId);
  }
  const suffix = segments.length > 0 ? `/${segments.join('/')}` : '';
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${relationshipId}/owner-memory${suffix}`,
      { method, headers, body, cache: 'no-store' }
    );
  } catch (error) {
    logServerFailure('web.owner_memory.request_failed', error);
    return problem(503, 'OWNER_MEMORY_UNAVAILABLE', correlationId);
  }
  const payload = await readServerResponse(upstream, 'web.owner_memory.response_invalid', {
    code: 'OWNER_MEMORY_UNAVAILABLE',
    status: upstream.status,
  });
  const source = payload && typeof payload === 'object' ? (payload as Record<string, unknown>) : {};
  if (upstream.status < 400) return NextResponse.json(payload ?? {}, { status: upstream.status, headers: noStore });
  // Only a known code crosses back to the browser.
  const code =
    typeof source.code === 'string' && /^[a-z_]{3,64}$/.test(source.code) ? source.code : 'owner_memory_unavailable';
  return NextResponse.json(
    { code, status: upstream.status, correlationId },
    { status: upstream.status, headers: noStore }
  );
}
