import 'server-only';

// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches screen, package G)
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import { readRequestJson } from '@/lib/server-failure-boundary';
import { type NextRequest, NextResponse } from 'next/server';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const maximumBodyLength = 8_192;
const keyPattern = /^[a-z][a-z0-9_]{1,80}$/;

const unavailable = { code: 'FOUNDER_SWITCHES_UNAVAILABLE', title: 'The switches are temporarily unavailable.' };

// The browser may only list the switches and change or clear one key; the Business Platform decides who may, and it
// asks for the multi-factor step-up on every change.
export function founderSwitchRouteAllowed(method: string, segments: readonly string[]): boolean {
  const verb = method.toUpperCase();
  if (verb === 'GET') return segments.length === 0;
  return (verb === 'PUT' || verb === 'DELETE') && segments.length === 1 && keyPattern.test(segments[0]);
}

export async function proxyFounderSwitches(
  request: NextRequest,
  accessToken: string,
  segments: readonly string[]
): Promise<Response> {
  const method = request.method.toUpperCase();
  if (!founderSwitchRouteAllowed(method, segments)) {
    return NextResponse.json(
      { code: 'FOUNDER_SWITCHES_NOT_FOUND', title: 'The route was not found.' },
      { status: 404, headers: noStore }
    );
  }
  const headers: Record<string, string> = { Accept: 'application/json', Authorization: `Bearer ${accessToken}` };
  let body: string | undefined;
  if (method !== 'GET') {
    const parsed = await readRequestJson(request).catch(() => undefined);
    body = parsed === undefined ? undefined : JSON.stringify(parsed);
    if ((method === 'PUT' && body === undefined) || (body?.length ?? 0) > maximumBodyLength) {
      return NextResponse.json(
        { code: 'FOUNDER_SWITCHES_REQUEST_INVALID', title: 'The request body is missing or too large.' },
        { status: 400, headers: noStore }
      );
    }
    if (body !== undefined) headers['Content-Type'] = 'application/json';
  }
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/founder/switches${segments.length ? `/${segments[0]}` : ''}`,
      {
        method,
        headers,
        body,
        cache: 'no-store',
      }
    );
  } catch (error) {
    logServerFailure('web.founder_switches.request_failed', error);
    return NextResponse.json(unavailable, { status: 503, headers: noStore });
  }
  if (upstream.status === 204) return new Response(null, { status: 204, headers: noStore });
  const payload = await readServerResponse(upstream, 'web.founder_switches.response_invalid', unavailable);
  return NextResponse.json(payload ?? {}, { status: upstream.status, headers: noStore });
}
