// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { readRequestJson, withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { VIEW_AS_COOKIE, cleanViewAsLabel, isRegistrationId, notViewing } from '@/lib/view-as';
import { endView, openView, sealView, startView, viewCookieOptions } from '@/lib/view-as-server';

export const dynamic = 'force-dynamic';

const noStore = { 'Cache-Control': 'no-store' } as const;

const refuse = (status: number, code: string, title: string) =>
  NextResponse.json({ code, title }, { status, headers: noStore });

const sameOrigin = (request: NextRequest) =>
  isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin);

// What the banner reads: whether a view is on, the customer's masked label and when it ends. Never the ticket.
async function GETHandler(request: NextRequest) {
  const view = openView(request.cookies.get(VIEW_AS_COOKIE)?.value);
  return NextResponse.json(view ? { viewing: true, label: view.label, expiresAt: view.expiresAt } : notViewing, {
    headers: noStore,
  });
}

// Starts a view. Only the Founder, only from this site, and only when the Business Platform agrees: its switch is on, the customer is
// registered, and it signs a ticket that ends after 15 minutes.
async function POSTHandler(request: NextRequest) {
  if (!sameOrigin(request)) return refuse(403, 'ORIGIN_DENIED', 'Request origin is not allowed.');
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return refuse(401, 'SIGN_IN_REQUIRED', 'Secure sign in is required.');
  const access = await resolvePlatformAccess(accessToken);
  if (!access.founder) return refuse(403, 'FOUNDER_VIEW_AS_FORBIDDEN', 'Only the Founder may view as a customer.');
  const body = (await readRequestJson(request)) as { registrationId?: unknown; label?: unknown } | null;
  if (!body || !isRegistrationId(body.registrationId)) {
    return refuse(400, 'FOUNDER_VIEW_AS_REQUEST_INVALID', 'Choose a customer to view.');
  }
  const started = await startView(accessToken, body.registrationId);
  if (!started.ok) {
    const status = started.status === 403 || started.status === 404 ? started.status : 503;
    return refuse(status, started.code, 'The view did not start.');
  }
  const label = cleanViewAsLabel(typeof body.label === 'string' ? body.label : '') || 'A customer';
  const sealed = sealView({ ticket: started.ticket, label, expiresAt: started.expiresAt });
  if (!sealed) return refuse(503, 'FOUNDER_VIEW_AS_UNAVAILABLE', 'The view could not be kept.');
  const response = NextResponse.json({ viewing: true, label, expiresAt: started.expiresAt }, { headers: noStore });
  response.cookies.set(VIEW_AS_COOKIE, sealed, viewCookieOptions(started.expiresAt));
  return response;
}

// Ends the view. It never refuses a person who only wants out: the cookie is always cleared, and the end is recorded when the
// ticket is still good.
async function DELETEHandler(request: NextRequest) {
  if (!sameOrigin(request)) return refuse(403, 'ORIGIN_DENIED', 'Request origin is not allowed.');
  const view = openView(request.cookies.get(VIEW_AS_COOKIE)?.value);
  const accessToken = await accessTokenFromRequest(request);
  if (view && accessToken) await endView(accessToken, view.ticket);
  const response = NextResponse.json(notViewing, { headers: noStore });
  response.cookies.set(VIEW_AS_COOKIE, '', viewCookieOptions(new Date(0).toISOString()));
  return response;
}

export const GET = withServerFailureBoundary('web.founder.view_as.get_failed', GETHandler);
export const POST = withServerFailureBoundary('web.founder.view_as.post_failed', POSTHandler);
export const DELETE = withServerFailureBoundary('web.founder.view_as.delete_failed', DELETEHandler);
