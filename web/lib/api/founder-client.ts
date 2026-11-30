'use client';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012, WC186-R014, WC186-R015
// Constitutional basis: C-023, C-059, C-063, C-088

import type { FounderProblem, FounderResult } from '@/lib/api/founder';

const apiBase = '/api/admin/founder/';

// Browser-only: the Founder screens call the same-origin proxy; a transport failure becomes an explicit unavailable state.
export async function founderCall<T>(method: 'GET' | 'POST', path: string, body?: unknown): Promise<FounderResult<T>> {
  const headers: Record<string, string> = { Accept: 'application/json', 'X-Correlation-ID': crypto.randomUUID() };
  const init: RequestInit = { method, headers, cache: 'no-store', credentials: 'same-origin' };
  if (method === 'POST') {
    headers['Idempotency-Key'] = crypto.randomUUID();
    headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body ?? {});
  }
  let response: Response;
  try {
    response = await fetch(`${apiBase}${path}`, init);
  } catch {
    return { ok: false, status: 0, problem: { code: 'FOUNDER_UNAVAILABLE' } };
  }
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (response.ok) return { ok: true, status: response.status, data: payload as T };
  return {
    ok: false,
    status: response.status,
    problem: (payload !== null && typeof payload === 'object' ? payload : {}) as FounderProblem,
  };
}
