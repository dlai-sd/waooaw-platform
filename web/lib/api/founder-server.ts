import 'server-only';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012, WC186-R013, WC186-R014, WC186-R015
// Constitutional basis: C-023, C-059, C-063, C-088

import { redirect } from 'next/navigation';
import { NextResponse, type NextRequest } from 'next/server';
import type { FounderAlert, FounderProblem, FounderResult } from '@/lib/api/founder';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { getServerAccessToken } from '@/lib/server-auth';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { readRequestJson } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const uuid = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
const uuidPattern = new RegExp(`^${uuid}$`, 'i');
const maximumBodyLength = 16_384;

// The routes the Founder screens call, and nothing else: a method and the shape of the path.
const routes: ReadonlyArray<{ method: 'GET' | 'POST'; pattern: RegExp }> = [
  { method: 'GET', pattern: /^sales$/ },
  { method: 'GET', pattern: new RegExp(`^sales/${uuid}$`, 'i') },
  { method: 'GET', pattern: /^money$/ },
  { method: 'GET', pattern: /^money\/tax-documents$/ },
  { method: 'GET', pattern: /^money\/discrepancies$/ },
  { method: 'POST', pattern: /^money\/gate$/ },
  { method: 'POST', pattern: new RegExp(`^money/discrepancies/${uuid}/resolve$`, 'i') },
  { method: 'GET', pattern: new RegExp(`^packages/${uuid}/hire-impact$`, 'i') },
  { method: 'GET', pattern: /^alerts$/ },
];

export function founderRouteAllowed(method: string, segments: readonly string[]): boolean {
  const path = segments.join('/');
  return routes.some((route) => route.method === method && route.pattern.test(path));
}

export type FounderPageSession = { accessToken: string };

// A signed-in person without the Founder role gets the same plain not-permitted page as the other Founder screens.
export async function requireFounderPage(): Promise<FounderPageSession> {
  const accessToken = await getServerAccessToken();
  if (!accessToken) redirect('/home');
  const access = await resolvePlatformAccess(accessToken);
  if (!access.founder) redirect('/403');
  return { accessToken };
}

// Server-side read; null means the Business Platform or the billing owner could not be reached.
export async function founderRead<T>(accessToken: string, path: string): Promise<FounderResult<T>> {
  try {
    const response = await fetch(`${businessPlatformUrl}/api/v1/founder/${path}`, {
      headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` },
      cache: 'no-store',
    });
    const payload = await readServerResponse(response, 'web.admin.founder.response_invalid', {});
    if (response.ok) return { ok: true, status: response.status, data: payload as T };
    return { ok: false, status: response.status, problem: (payload ?? {}) as FounderProblem };
  } catch (error) {
    logServerFailure('web.admin.founder.read_failed', error);
    return { ok: false, status: 503, problem: { code: 'FOUNDER_UNAVAILABLE' } };
  }
}

// Reading the alerts is what raises them: each money event is recorded once, the first time anyone looks.
export async function loadFounderAlerts(accessToken: string): Promise<FounderAlert[] | null> {
  const result = await founderRead<{ alerts: FounderAlert[] }>(accessToken, 'alerts');
  return result.ok ? result.data.alerts : null;
}

function problem(status: number, code: string, title: string, correlationId: string) {
  return NextResponse.json(
    { type: 'about:blank', title, status, code, correlationId },
    { status, headers: { ...noStore, 'X-Correlation-ID': correlationId } }
  );
}

export async function proxyFounder(
  request: NextRequest,
  accessToken: string,
  segments: readonly string[]
): Promise<Response> {
  const method = request.method.toUpperCase();
  const correlationHeader = request.headers.get('x-correlation-id');
  const correlationId =
    correlationHeader && uuidPattern.test(correlationHeader) ? correlationHeader : crypto.randomUUID();
  // Who may do what is decided by the Business Platform; this only keeps a person without the role from asking.
  const access = await resolvePlatformAccess(accessToken);
  if (!access.founder) return problem(403, 'FOUNDER_FORBIDDEN', 'Only the Founder may do this.', correlationId);
  if (!founderRouteAllowed(method, segments)) {
    return problem(404, 'FOUNDER_NOT_FOUND', 'The route was not found.', correlationId);
  }
  const headers: Record<string, string> = {
    Accept: 'application/json',
    Authorization: `Bearer ${accessToken}`,
    'X-Correlation-ID': correlationId,
  };
  let body: string | undefined;
  if (method === 'POST') {
    const idempotencyKey = request.headers.get('idempotency-key');
    if (!idempotencyKey || !uuidPattern.test(idempotencyKey)) {
      return problem(400, 'FOUNDER_REQUEST_INVALID', 'An idempotency key is required.', correlationId);
    }
    const parsed = await readRequestJson(request).catch(() => undefined);
    body = parsed === undefined ? undefined : JSON.stringify(parsed);
    if (body === undefined || body.length > maximumBodyLength) {
      return problem(400, 'FOUNDER_REQUEST_INVALID', 'The request body is missing or too large.', correlationId);
    }
    headers['Idempotency-Key'] = idempotencyKey;
    headers['Content-Type'] = 'application/json';
  }
  const limit = request.nextUrl.searchParams.get('limit');
  const query = limit !== null && /^\d{1,3}$/.test(limit) ? `?limit=${limit}` : '';
  let upstream: Response;
  try {
    upstream = await fetch(`${businessPlatformUrl}/api/v1/founder/${segments.join('/')}${query}`, {
      method,
      headers,
      body,
      cache: 'no-store',
    });
  } catch (error) {
    logServerFailure('web.admin.founder.request_failed', error);
    return problem(503, 'FOUNDER_UNAVAILABLE', 'The billing service is temporarily unavailable.', correlationId);
  }
  const payload = await readServerResponse(upstream, 'web.admin.founder.response_invalid', {
    type: 'about:blank',
    title: 'The billing service is temporarily unavailable.',
    status: upstream.status,
    code: 'FOUNDER_UNAVAILABLE',
    correlationId,
  });
  return NextResponse.json(payload ?? {}, {
    status: upstream.status,
    headers: { ...noStore, 'X-Correlation-ID': correlationId },
  });
}
