import 'server-only';

// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.4
// Constitutional basis: C-009, C-049, C-059, C-063, C-065

import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { readRequestJson } from '@/lib/server-failure-boundary';
import { type NextRequest, NextResponse } from 'next/server';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const maximumBodyLength = 8_192;
const typePattern = /^(\*|[a-z][a-z0-9_]{1,99})$/;
const keyPattern = /^[a-z][a-z0-9_]{2,63}$/;
const languages = new Set(['en', 'hi', 'mr']);

const unavailable = {
  code: 'FOUNDER_QUALITY_THRESHOLDS_UNAVAILABLE',
  title: 'The quality thresholds are temporarily unavailable.',
};

// The browser may list the values, change, clear or keep one value of one professional type, and export a snapshot; the
// Business Platform decides who may and asks for the multi-factor step-up on every change.
export function founderThresholdRouteAllowed(method: string, segments: readonly string[]): boolean {
  const verb = method.toUpperCase();
  if (verb === 'GET') return segments.length === 0;
  if (verb === 'POST' && segments.length === 1) return segments[0] === 'snapshots';
  if (verb === 'POST' && segments.length === 3)
    return segments[2] === 'accept' && typePattern.test(segments[0]) && keyPattern.test(segments[1]);
  return (
    (verb === 'PUT' || verb === 'DELETE') &&
    segments.length === 2 &&
    typePattern.test(segments[0]) &&
    keyPattern.test(segments[1])
  );
}

export async function proxyFounderThresholds(
  request: NextRequest,
  accessToken: string,
  segments: readonly string[]
): Promise<Response> {
  const method = request.method.toUpperCase();
  const language = request.nextUrl.searchParams.get('language');
  if (!founderThresholdRouteAllowed(method, segments) || (language !== null && !languages.has(language))) {
    return NextResponse.json(
      { code: 'FOUNDER_QUALITY_THRESHOLDS_NOT_FOUND', title: 'The route was not found.' },
      { status: 404, headers: noStore }
    );
  }
  const headers: Record<string, string> = { Accept: 'application/json', Authorization: `Bearer ${accessToken}` };
  let body: string | undefined;
  if (method !== 'GET' && !(method === 'POST' && segments[0] === 'snapshots')) {
    const parsed = await readRequestJson(request).catch(() => undefined);
    body = parsed === undefined ? undefined : JSON.stringify(parsed);
    if (body === undefined || body.length > maximumBodyLength) {
      return NextResponse.json(
        { code: 'FOUNDER_QUALITY_THRESHOLDS_REQUEST_INVALID', title: 'The request body is missing or too large.' },
        { status: 400, headers: noStore }
      );
    }
    headers['Content-Type'] = 'application/json';
  }
  const path = segments.map((segment) => encodeURIComponent(segment)).join('/');
  const query = language ? `?language=${language}` : '';
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/founder/quality-thresholds${path ? `/${path}` : ''}${query}`,
      {
        method,
        headers,
        body,
        cache: 'no-store',
      }
    );
  } catch (error) {
    logServerFailure('web.founder_quality_thresholds.request_failed', error);
    return NextResponse.json(unavailable, { status: 503, headers: noStore });
  }
  if (upstream.status === 204) return new Response(null, { status: 204, headers: noStore });
  const payload = await readServerResponse(upstream, 'web.founder_quality_thresholds.response_invalid', unavailable);
  return NextResponse.json(payload ?? {}, { status: upstream.status, headers: noStore });
}
