import 'server-only';

// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.1 to §6.6 (WC220-R031, WC220-R032, WC220-R033, WC220-R034)
// Constitutional basis: C-001, C-059, C-101

import {
  type NativeTrialFacts,
  noTrialFacts,
  readHirePlan,
  readHireStart,
  readTrialStatus,
  readTrialStory,
} from '@/lib/native-conversation/trial';
import { logServerFailure } from '@/lib/server-failure';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';

// The reads of the trial and the hire, and nothing else: the Business Platform decides everything and computes every date.
export type TrialRead =
  | 'trial-status'
  | 'trial-story'
  | 'hire-start'
  | 'hire-plan'
  | 'trial-retention'
  | 'trial-hire-continuity'
  | 'package-fit';

// The upstream answer as sent, or null when it cannot be read (switch off answers `{switchOn: false}`, which is an answer).
export async function readTrialJson(
  relationshipId: string,
  accessToken: string,
  read: TrialRead
): Promise<unknown | null> {
  try {
    const response = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/${read}`,
      { headers: { Accept: 'application/json', Authorization: `Bearer ${accessToken}` }, cache: 'no-store' }
    );
    return response.ok ? await response.json() : null;
  } catch (error) {
    logServerFailure('web.api.native_trial.failed', error);
    return null;
  }
}

// A trial relationship reads its status and story; a hire reads its start date and its plan. Never throws: a part that cannot be
// read is null and the page then says nothing about it.
export async function getNativeTrialFacts(
  relationshipId: string,
  accessToken: string,
  hired: boolean
): Promise<NativeTrialFacts> {
  if (hired) {
    const [start, plan] = await Promise.all([
      readTrialJson(relationshipId, accessToken, 'hire-start'),
      readTrialJson(relationshipId, accessToken, 'hire-plan'),
    ]);
    return { ...noTrialFacts, hireStart: readHireStart(start), hirePlan: readHirePlan(plan) };
  }
  const [status, story] = await Promise.all([
    readTrialJson(relationshipId, accessToken, 'trial-status'),
    readTrialJson(relationshipId, accessToken, 'trial-story'),
  ]);
  return { ...noTrialFacts, status: readTrialStatus(status), story: readTrialStory(story) };
}

// The owner's confirmation of the plan, after payment. The answer is passed on as it came: 200, 404 or 409 with `{result: {outcome}}`.
export async function confirmHirePlan(
  relationshipId: string,
  accessToken: string,
  planDigest: string
): Promise<{ status: number; body: unknown }> {
  try {
    const response = await fetch(
      `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/hire-plan/confirm`,
      {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${accessToken}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ planDigest, confirmation: 'CONFIRM_PLAN' }),
        cache: 'no-store',
      }
    );
    const body = await response.json().catch((error) => {
      logServerFailure('web.api.native_trial.confirm_body_unreadable', error);
      return {};
    });
    return { status: response.status, body };
  } catch (error) {
    logServerFailure('web.api.native_trial.confirm_failed', error);
    return { status: 503, body: { title: 'The confirmation is unavailable just now.' } };
  }
}
