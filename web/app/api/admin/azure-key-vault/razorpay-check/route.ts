// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R004
// Constitutional basis: C-023, C-059, C-063

import { type NextRequest, NextResponse } from 'next/server';
import { authorizeVaultCall, vaultFailure, vaultGet, vaultJson, type VaultCall } from '@/lib/key-vault-access';
import { checkRazorpayKeys, razorpayKeyIdSecret, razorpayKeySecretSecret } from '@/lib/razorpay-check';
import { isSameOriginRequest } from '@/lib/same-origin-request';
import { withServerFailureBoundary } from '@/lib/server-failure-boundary';

const noStore = { 'Cache-Control': 'no-store' } as const;

// The value of one secret, or the response that says why it could not be read.
async function secretValue(call: Extract<VaultCall, { ok: true }>, name: string): Promise<string | NextResponse> {
  const response = await vaultGet(call, `/secrets/${name}?api-version=7.4`);
  if (!response.ok) return vaultFailure(response.status);
  const body = await vaultJson<{ value: unknown }>(response);
  return typeof body.value === 'string' && body.value ? body.value : vaultFailure(502);
}

// Reads the Razorpay key pair from the vault and asks Razorpay one read-only question with it. Answers whether the pair
// in the vault is accepted; the values are never returned or logged.
async function POSTHandler(request: NextRequest): Promise<Response> {
  if (!isSameOriginRequest(request, process.env.NEXTAUTH_URL ?? request.nextUrl.origin))
    return NextResponse.json({ title: 'Request origin is not permitted.' }, { status: 403, headers: noStore });
  const call = await authorizeVaultCall(request);
  if (!call.ok) return call.response;
  const keyId = await secretValue(call, razorpayKeyIdSecret);
  if (typeof keyId !== 'string') return keyId;
  const keySecret = await secretValue(call, razorpayKeySecretSecret);
  if (typeof keySecret !== 'string') return keySecret;
  const check = await checkRazorpayKeys(keyId.trim(), keySecret.trim());
  return NextResponse.json(
    { provider: 'razorpay', checkedAt: new Date().toISOString(), ...check },
    { headers: noStore }
  );
}

export const POST = withServerFailureBoundary('web.admin.azure.key.vault.razorpay_check_failed', POSTHandler);
