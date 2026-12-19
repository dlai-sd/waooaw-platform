// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008, WC220-R019)
// Constitutional basis: C-001, C-059, C-101

import type { InitOverrideFunction } from '@/lib/api/generated/runtime';
import type { PublicNoticePayload } from '@/lib/public-notice';

// The delivered generated client writes only the fields its schema names. The Business Platform's continuation request carries one more,
// `publicNotice` (noticeVersion, textDigest, language, scope, websiteUrl), so it rides on the request body here and survives a regeneration
// of the client, whichever schema that later carries.
export function continuationInit(notice: PublicNoticePayload | null): RequestInit | InitOverrideFunction {
  if (!notice) return { cache: 'no-store' };
  return async ({ init }) => ({
    cache: 'no-store',
    body: { ...(init.body as Record<string, unknown>), publicNotice: notice } as unknown as BodyInit,
  });
}
