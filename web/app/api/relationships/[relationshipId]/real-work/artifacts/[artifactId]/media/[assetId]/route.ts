// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09, S10 (M04-A04-01, M04-A04-02, ADD-13)
// Constitutional basis: C-001, C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { logServerFailure } from '@/lib/server-failure';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const assetPattern = /^[A-Za-z0-9._-]{1,128}$/;
// Only a picture a browser can safely draw is relayed; anything else is treated as not available.
const imageTypes = new Set(['image/png', 'image/jpeg', 'image/webp', 'image/gif']);
const privateHeaders = { 'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff' } as const;

const notFound = () => NextResponse.json({ title: 'Not found.' }, { status: 404, headers: privateHeaders });

// The Business Platform decides access (membership, tenant scope, the asset the artifact itself lists, its digest). This route
// relays the picture to its owner with the caller's token and never builds or exposes a URL.
async function GETHandler(
  request: NextRequest,
  { params }: { params: Promise<{ relationshipId: string; artifactId: string; assetId: string }> }
) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { relationshipId, artifactId, assetId } = await params;
  if (!uuidPattern.test(relationshipId) || !uuidPattern.test(artifactId) || !assetPattern.test(assetId))
    return notFound();
  let upstream: Response;
  try {
    upstream = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/real-work/artifacts/${encodeURIComponent(artifactId)}/media/${encodeURIComponent(assetId)}`,
      { headers: { Authorization: `Bearer ${accessToken}` }, cache: 'no-store' }
    );
  } catch (error) {
    logServerFailure('web.real_work.media.request_failed', error);
    return notFound();
  }
  const type = (upstream.headers.get('content-type') ?? '').split(';')[0].trim().toLowerCase();
  if (!upstream.ok || !imageTypes.has(type)) return notFound();
  return new NextResponse(upstream.body, { status: 200, headers: { ...privateHeaders, 'Content-Type': type } });
}

export const GET = withServerFailureBoundary('web.real_work.media.get_failed', GETHandler);
