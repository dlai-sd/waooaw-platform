// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R004
// Constitutional basis: C-023, C-059, C-063

import { logServerFailure } from '@/lib/server-failure';

export type RazorpayCheckResult = 'OK' | 'AUTH_FAILED' | 'PROVIDER_ERROR' | 'TIMEOUT' | 'UNREACHABLE';

export type RazorpayCheck = {
  result: RazorpayCheckResult;
  httpStatus?: number;
  latencyMs: number;
  mode: 'test' | 'live' | 'unknown';
  keyId: string;
};

export const razorpayKeyIdSecret = 'razorpay-test-key-id';
export const razorpayKeySecretSecret = 'razorpay-test-key-secret';

export function razorpayMode(keyId: string): RazorpayCheck['mode'] {
  if (keyId.startsWith('rzp_test_')) return 'test';
  if (keyId.startsWith('rzp_live_')) return 'live';
  return 'unknown';
}

export function classifyRazorpayStatus(status: number): RazorpayCheckResult {
  if (status >= 200 && status < 300) return 'OK';
  if (status === 401 || status === 403) return 'AUTH_FAILED';
  return 'PROVIDER_ERROR';
}

// One read-only call (the newest payment) with the key pair that is in the vault: it proves the pair is valid and that
// Razorpay answers, and it changes nothing at Razorpay. Neither value leaves this function.
export async function checkRazorpayKeys(
  keyId: string,
  keySecret: string,
  fetchImpl: typeof fetch = fetch,
  now: () => number = Date.now
): Promise<RazorpayCheck> {
  const started = now();
  const base = { mode: razorpayMode(keyId), keyId } as const;
  try {
    const response = await fetchImpl('https://api.razorpay.com/v1/payments?count=1', {
      headers: { Authorization: `Basic ${Buffer.from(`${keyId}:${keySecret}`).toString('base64')}` },
      cache: 'no-store',
      signal: AbortSignal.timeout(10_000),
    });
    return {
      ...base,
      result: classifyRazorpayStatus(response.status),
      httpStatus: response.status,
      latencyMs: now() - started,
    };
  } catch (error) {
    logServerFailure('web.admin.key_vault.razorpay_unreachable', error);
    const timedOut = error instanceof Error && (error.name === 'TimeoutError' || error.name === 'AbortError');
    return { ...base, result: timedOut ? 'TIMEOUT' : 'UNREACHABLE', latencyMs: now() - started };
  }
}
