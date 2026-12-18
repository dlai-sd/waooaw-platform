// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.6 (WC220-R048)
// Constitutional basis: C-001, C-049, C-059, C-101

import { readServerResponse } from '@/lib/server-failure';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { type NextRequest, NextResponse } from 'next/server';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

// The place of a trial start that is waiting for room or for the Founder to reopen starts: its place in line, in honest words and
// never as a countdown. The Business Platform answers `{intentId, switchOn, queuedAdmission}`.
async function GETHandler(request: NextRequest, { params }: { params: Promise<{ intentId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { intentId } = await params;
  if (!uuidPattern.test(intentId)) return NextResponse.json({ title: 'The request is invalid.' }, { status: 400 });
  const response = await fetch(`${businessPlatformUrl}/api/v1/acquisition/queue/${intentId}`, {
    headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` },
    cache: 'no-store',
  });
  const payload = await readServerResponse(response, 'web.acquisition.queue.response_invalid', {
    title: 'The place in line is unavailable.',
  });
  return NextResponse.json(payload, { status: response.status, headers: { 'Cache-Control': 'no-store' } });
}

export const GET = withServerFailureBoundary('web.acquisition.queue.intentid.get_failed', GETHandler);
