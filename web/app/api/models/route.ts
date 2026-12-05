// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R003, WC198-R005
// Constitutional basis: C-023, C-049, C-059

import { type NextRequest, NextResponse } from 'next/server';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { logServerFailure } from '@/lib/server-failure';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { 'Cache-Control': 'no-store' } as const;

// The models the Founder has switched on, for the customer's picker: name, version, cost level, guidance.
async function list(request: NextRequest) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ items: [] }, { status: 401, headers: noStore });
  try {
    const upstream = await fetch(`${businessPlatformUrl}/api/v1/models`, {
      headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` },
      cache: 'no-store',
    });
    if (!upstream.ok) return NextResponse.json({ items: [] }, { status: upstream.status, headers: noStore });
    const items: unknown = await upstream.json();
    return NextResponse.json({ items: Array.isArray(items) ? items : [] }, { headers: noStore });
  } catch (error) {
    logServerFailure('web.models.list_failed', error);
    return NextResponse.json({ items: [] }, { status: 503, headers: noStore });
  }
}

export const GET = withServerFailureBoundary('web.models.get_failed', list);
