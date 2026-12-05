'use client';

// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R002, WC198-R004
// Constitutional basis: C-023, C-051, C-059, C-063

export type CostTier = 'FREE' | 'LOW' | 'MEDIUM' | 'HIGH';

export const COST_TIERS: { value: CostTier; label: string; hint: string }[] = [
  { value: 'FREE', label: 'Free', hint: 'A free tier or a model you host. Good for first questions in a Trial.' },
  { value: 'LOW', label: 'Low', hint: 'Cheap per message. Good for everyday replies.' },
  { value: 'MEDIUM', label: 'Medium', hint: 'Balanced cost and quality for plans and drafts.' },
  { value: 'HIGH', label: 'High', hint: 'Best quality, highest cost. For decisions that matter.' },
];

export type ModelSummary = {
  modelId: string;
  providerId: string;
  providerName: string;
  providerDisplayName: string | null;
  displayName: string;
  version: string;
  endpointUrl: string | null;
  costTier: CostTier;
  enabled: boolean;
  trialDefault: boolean;
  guidance: string | null;
  updatedAt: string;
};

export type ModelInput = {
  providerId?: string;
  displayName?: string;
  version?: string;
  endpointUrl?: string;
  costTier?: CostTier;
  enabled?: boolean;
  trialDefault?: boolean;
  guidance?: string;
};

export type ModelProblem = { code?: string; title?: string; detail?: string };
export type ModelResult<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; problem: ModelProblem };

const apiBase = '/api/admin/models';

// Browser-only: calls the same-origin proxy. A transport failure becomes an explicit unavailable state.
export async function modelCall<T>(
  method: 'GET' | 'POST' | 'PATCH' | 'DELETE',
  path: string,
  body?: unknown
): Promise<ModelResult<T>> {
  const headers: Record<string, string> = { Accept: 'application/json', 'X-Correlation-ID': crypto.randomUUID() };
  const init: RequestInit = { method, headers, cache: 'no-store', credentials: 'same-origin' };
  if (method === 'POST' || method === 'PATCH') {
    headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body ?? {});
  }
  let response: Response;
  try {
    response = await fetch(`${apiBase}${path}`, init);
  } catch {
    return { ok: false, status: 0, problem: { code: 'MODEL_UNAVAILABLE' } };
  }
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (response.ok) return { ok: true, status: response.status, data: payload as T };
  const problem = (payload !== null && typeof payload === 'object' ? payload : {}) as ModelProblem;
  return { ok: false, status: response.status, problem };
}

/** Plain words for a refused change. The server's own sentence is used when it sent one. */
export function modelProblemText(problem: ModelProblem): string {
  if (problem.code === 'MODEL_STEP_UP_REQUIRED') return 'This change needs a fresh multi-factor sign-in.';
  if (problem.code === 'MODEL_UNAVAILABLE') return 'The model list could not be reached. Nothing was changed.';
  return problem.detail ?? problem.title ?? 'That did not work. Nothing was changed.';
}
