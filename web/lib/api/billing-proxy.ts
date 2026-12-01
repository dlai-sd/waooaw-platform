import 'server-only';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006, WC186-R008
// Constitutional basis: C-023, C-026, C-059, C-063

import { NextResponse, type NextRequest } from 'next/server';
import { getCustomerProfile } from '@/lib/api/identity';
import { logServerFailure } from '@/lib/server-failure';
import { readRequestJson } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;
const uuid = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
const uuidPattern = new RegExp(`^${uuid}$`, 'i');
const maximumBody = 16384;

type Method = 'GET' | 'POST' | 'PUT';

const allowedRoutes: ReadonlyArray<{ method: Method; pattern: RegExp; idempotent?: boolean }> = [
  { method: 'GET', pattern: /^overview$/ },
  { method: 'GET', pattern: /^profile$/ },
  { method: 'PUT', pattern: /^profile$/ },
  { method: 'GET', pattern: new RegExp(`^documents/${uuid}$`, 'i') },
  { method: 'GET', pattern: new RegExp(`^relationships/${uuid}/plans$`, 'i') },
  { method: 'POST', pattern: new RegExp(`^relationships/${uuid}/consequence$`, 'i') },
  { method: 'POST', pattern: new RegExp(`^relationships/${uuid}/changes$`, 'i'), idempotent: true },
  { method: 'GET', pattern: new RegExp(`^relationships/${uuid}/evidence-exports/${uuid}$`, 'i') },
  { method: 'POST', pattern: new RegExp(`^relationships/${uuid}/evidence-export$`, 'i'), idempotent: true },
];

export function billingRoute(method: string, segments: readonly string[]) {
  const path = segments.join('/');
  const route = allowedRoutes.find((item) => item.method === method && item.pattern.test(path));
  if (!route) return undefined;
  return { path: path === 'overview' ? '' : `/${path}`, idempotent: route.idempotent === true };
}

function problem(status: number, code: string, title: string, correlationId: string) {
  return NextResponse.json(
    { type: 'about:blank', title, detail: title, status, code, correlationId },
    { status, headers: { ...noStore, 'X-Correlation-ID': correlationId } }
  );
}

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (char) => `&#${char.charCodeAt(0)};`);
}

/** A tax document as a stand-alone page that opens in the browser and prints cleanly: the owner's escaped markup in a plain page that may run nothing. */
function documentFile(document: { documentNumber?: unknown; body?: unknown }, correlationId: string): Response {
  const number = typeof document.documentNumber === 'string' ? document.documentNumber : 'document';
  const body = typeof document.body === 'string' ? document.body : '';
  const style =
    'body{font-family:system-ui,sans-serif;margin:2rem;color:#111}article{max-width:52rem;margin:0 auto}' +
    'table{border-collapse:collapse;width:100%}th,td{border:1px solid #999;padding:.4rem .6rem;text-align:left}' +
    '@page{size:A4;margin:14mm}' +
    '@media print{body{margin:0;font-size:11pt;color:#000}article{max-width:none}h1{font-size:16pt}h2{font-size:12pt;margin:1rem 0 .25rem}' +
    'th,td{border-color:#000}thead{display:table-header-group}tr{break-inside:avoid}}';
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${escapeHtml(number)}</title><style>${style}</style></head><body>${body}</body></html>`;
  return new Response(html, {
    status: 200,
    headers: {
      ...noStore,
      'Content-Type': 'text/html; charset=utf-8',
      'Content-Disposition': `inline; filename="${number.replace(/[^A-Za-z0-9._-]+/g, '-')}.html"`,
      'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'",
      'X-Content-Type-Options': 'nosniff',
      'X-Correlation-ID': correlationId,
    },
  });
}

/** The name the customer gave at registration, offered as the legal name before a billing profile exists. */
async function registeredName(accessToken: string): Promise<string | null> {
  try {
    const profile = await getCustomerProfile(accessToken);
    return profile.organizationDisplayName?.trim() || profile.displayName?.trim() || null;
  } catch (error) {
    logServerFailure('web.billing.suggested_name_failed', error);
    return null;
  }
}

export async function proxyBilling(
  request: NextRequest,
  accessToken: string,
  segments: readonly string[]
): Promise<Response> {
  const method = request.method.toUpperCase();
  const correlationId = crypto.randomUUID();
  const route = billingRoute(method, segments);
  if (!route) return problem(404, 'BILLING_ROUTE_NOT_FOUND', 'That billing page was not found.', correlationId);

  const headers: Record<string, string> = {
    Accept: 'application/json',
    Authorization: `Bearer ${accessToken}`,
    'X-Correlation-ID': correlationId,
  };
  let body: string | undefined;
  if (method === 'POST' || method === 'PUT') {
    if (route.idempotent) {
      const key = request.headers.get('idempotency-key');
      if (!key || !uuidPattern.test(key))
        return problem(400, 'IDEMPOTENCY_KEY_REQUIRED', 'A request key is required.', correlationId);
      headers['Idempotency-Key'] = key;
    }
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(await readRequestJson(request));
    if (body.length > maximumBody) return problem(400, 'REQUEST_TOO_LARGE', 'The request is too large.', correlationId);
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${businessPlatformUrl}/api/v1/customer/billing${route.path}`, {
      method,
      headers,
      body,
      cache: 'no-store',
    });
  } catch (error) {
    logServerFailure('web.billing.request_failed', error);
    return problem(503, 'BILLING_UNAVAILABLE', 'Billing did not answer. Nothing was changed.', correlationId);
  }

  let payload: unknown;
  try {
    payload = await upstream.json();
  } catch (error) {
    logServerFailure('web.billing.response_invalid', error, { status: upstream.status });
    return problem(503, 'BILLING_UNAVAILABLE', 'Billing did not answer. Nothing was changed.', correlationId);
  }
  if (route.path.startsWith('/documents/') && upstream.ok && payload && typeof payload === 'object')
    return documentFile(payload as { documentNumber?: unknown; body?: unknown }, correlationId);
  if (
    method === 'GET' &&
    route.path === '/profile' &&
    upstream.ok &&
    payload &&
    typeof payload === 'object' &&
    (payload as { profile?: unknown }).profile === null
  )
    payload = { ...(payload as object), suggestedName: await registeredName(accessToken) };
  return NextResponse.json(payload, {
    status: upstream.status,
    headers: { ...noStore, 'X-Correlation-ID': correlationId },
  });
}
