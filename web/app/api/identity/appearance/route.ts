// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R004
// Constitutional basis: C-026 (Tenant Isolation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { type NextRequest, NextResponse } from 'next/server';
import { getPortalAppearance, identityProblem, replacePortalAppearance } from '@/lib/api/identity';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { readRequestJson, withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { isValidAppearance } from '@/lib/skin';

const headers = { 'Cache-Control': 'no-store' };
const reply = (status: number, title: string) => NextResponse.json({ title }, { status, headers });

async function GETHandler(request: NextRequest) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return reply(401, 'Secure sign in is required.');
  try {
    return NextResponse.json({ appearance: await getPortalAppearance(accessToken) }, { headers });
  } catch (error) {
    const problem = await identityProblem(error);
    return NextResponse.json(problem.body, { status: problem.status, headers });
  }
}

async function PUTHandler(request: NextRequest) {
  if (!isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return reply(403, 'Appearance request is not allowed.');
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return reply(401, 'Secure sign in is required.');
  const body = await readRequestJson(request);
  const appearance = body !== null && typeof body === 'object' && 'appearance' in body ? body.appearance : undefined;
  if (typeof appearance !== 'string' || !isValidAppearance(appearance))
    return reply(400, 'Appearance must be made only of the known look and layout choices.');
  try {
    return NextResponse.json({ appearance: await replacePortalAppearance(accessToken, appearance) }, { headers });
  } catch (error) {
    const problem = await identityProblem(error);
    return NextResponse.json(problem.body, { status: problem.status, headers });
  }
}

export const GET = withServerFailureBoundary('web.identity.appearance.get_failed', GETHandler);
export const PUT = withServerFailureBoundary('web.identity.appearance.put_failed', PUTHandler);
