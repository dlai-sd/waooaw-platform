import 'server-only';

// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R002, WC198-R003
// Constitutional basis: C-023, C-051, C-059, C-063

import { NextResponse, type NextRequest } from 'next/server';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { readRequestJson } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const uuid = '[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}';
const maximumBodyLength = 4096;

type ModelRoute = { method: 'GET' | 'POST' | 'PATCH' | 'DELETE'; pattern: RegExp };

// The Founder's model list operations and the provider's live model list; nothing else is ever proxied.
const modelRoutes: readonly ModelRoute[] = [
  { method: 'GET', pattern: /^$/ },
  { method: 'GET', pattern: new RegExp(`^provider-list/${uuid}$`) },
  { method: 'POST', pattern: /^$/ },
  { method: 'PATCH', pattern: new RegExp(`^${uuid}$`) },
  { method: 'DELETE', pattern: new RegExp(`^${uuid}$`) },
];

export function modelRouteAllowed(method: string, segments: readonly string[]): boolean {
  const path = segments.join('/');
  return modelRoutes.some((route) => route.method === method.toUpperCase() && route.pattern.test(path));
}

function problem(status: number, code: string, title: string, detail?: string) {
  return NextResponse.json({ type: 'about:blank', title, status, code, detail }, { status, headers: noStore });
}

// The list holds no secret, so the server's plain sentence (for example "the endpoint must be https") is relayed.
function relayedProblem(upstream: unknown, status: number) {
  const source = upstream && typeof upstream === 'object' ? (upstream as Record<string, unknown>) : {};
  const code =
    typeof source.code === 'string' && /^[A-Z_]{3,64}$/.test(source.code) ? source.code : 'MODEL_UNAVAILABLE';
  const title =
    typeof source.title === 'string' && source.title.length <= 200 ? source.title : 'The model list is unavailable.';
  const detail = typeof source.detail === 'string' && source.detail.length <= 300 ? source.detail : undefined;
  return problem(status, code, title, detail);
}

export async function proxyModelAdmin(
  request: NextRequest,
  accessToken: string,
  segments: readonly string[]
): Promise<Response> {
  const method = request.method.toUpperCase();
  if (!modelRouteAllowed(method, segments)) return problem(404, 'MODEL_NOT_FOUND', 'The model route was not found.');
  const headers: Record<string, string> = { Accept: 'application/json', Authorization: `Bearer ${accessToken}` };
  let body: string | undefined;
  if (method === 'POST' || method === 'PATCH') {
    const declared = Number(request.headers.get('content-length') ?? 0);
    if (declared > maximumBodyLength) return problem(413, 'MODEL_INVALID', 'The request body is too large.');
    const parsed = await readRequestJson(request).catch(() => undefined);
    if (parsed === null || parsed === undefined || typeof parsed !== 'object' || Array.isArray(parsed))
      return problem(400, 'MODEL_INVALID', 'The request body is missing or not valid.');
    body = JSON.stringify(parsed);
    if (body.length > maximumBodyLength) return problem(413, 'MODEL_INVALID', 'The request body is too large.');
    headers['Content-Type'] = 'application/json';
  }
  const target = `${businessPlatformUrl}/api/v1/admin/models${segments.length > 0 ? `/${segments.join('/')}` : ''}`;
  let upstream: Response;
  try {
    upstream = await fetch(target, { method, headers, body, cache: 'no-store' });
  } catch (error) {
    logServerFailure('web.admin.models.request_failed', error);
    return problem(503, 'MODEL_UNAVAILABLE', 'The model list is temporarily unavailable.');
  }
  if (upstream.status === 204) return new Response(null, { status: 204, headers: noStore });
  const payload = await readServerResponse(upstream, 'web.admin.models.response_invalid', {
    title: 'The model list is temporarily unavailable.',
    code: 'MODEL_UNAVAILABLE',
  });
  if (!upstream.ok) return relayedProblem(payload, upstream.status);
  return NextResponse.json(payload ?? {}, { status: upstream.status, headers: noStore });
}
