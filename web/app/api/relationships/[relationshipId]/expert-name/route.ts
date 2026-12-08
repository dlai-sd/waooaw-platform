// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003
// Constitutional basis: C-026 (Tenant Isolation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { type NextRequest, NextResponse } from 'next/server';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { readRequestJson, withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { cleanExpertName } from '@/lib/workbench/expert';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const headers = { 'Cache-Control': 'no-store' } as const;
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const reply = (status: number, title: string) => NextResponse.json({ title }, { status, headers });

const target = (relationshipId: string) =>
  `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/expert-name`;

type Params = { params: Promise<{ relationshipId: string }> };

async function GETHandler(request: NextRequest, { params }: Params) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return reply(401, 'Secure sign in is required.');
  const { relationshipId } = await params;
  if (!uuidPattern.test(relationshipId)) return reply(404, 'Not found.');
  const response = await fetch(target(relationshipId), {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: 'no-store',
  });
  if (!response.ok) return reply(response.status === 404 ? 404 : 502, 'The name could not be read.');
  return NextResponse.json(await response.json(), { headers });
}

async function PUTHandler(request: NextRequest, { params }: Params) {
  if (!isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return reply(403, 'This request is not allowed.');
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return reply(401, 'Secure sign in is required.');
  const { relationshipId } = await params;
  if (!uuidPattern.test(relationshipId)) return reply(404, 'Not found.');
  const body = await readRequestJson(request);
  const raw = body !== null && typeof body === 'object' && 'name' in body ? body.name : undefined;
  const name = typeof raw === 'string' ? cleanExpertName(raw) : null;
  if (!name)
    return reply(400, 'The name must be 2 to 24 letters, numbers, spaces, full stops, apostrophes or hyphens.');
  const response = await fetch(target(relationshipId), {
    method: 'PUT',
    headers: { Authorization: `Bearer ${accessToken}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
    cache: 'no-store',
  });
  if (!response.ok) return reply(response.status === 400 ? 400 : 502, 'The name could not be saved.');
  return NextResponse.json(await response.json(), { headers });
}

export const GET = withServerFailureBoundary('web.relationships.expert_name.get_failed', GETHandler);
export const PUT = withServerFailureBoundary('web.relationships.expert_name.put_failed', PUTHandler);
