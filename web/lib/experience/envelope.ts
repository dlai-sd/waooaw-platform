'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S01 (WC232-R005, EA-1 Option A)
// Constitutional basis: C-023, C-026, C-059, C-063

import { supportedLocales } from '@/lib/preferences';

// The interaction envelope shared by web, voice and WhatsApp. It carries no skill: the skill is a server-resolved
// mandate pin, so this module never sends a skillId and never defaults one.
export type ContributionKind = 'TEXT' | 'REVIEWED_VOICE';

export type InteractionEnvelope = {
  relationshipId: string;
  subject: { subjectId: string; subjectVersion: string };
  contextVersion: string;
  idempotencyKey: string;
  locale: string;
  contributionKind: ContributionKind;
  // The registered context the subject belongs to; presentation context only, never a skill.
  contextKey?: string;
  text?: string;
  acceptedVoiceContributionReference?: string;
};

export type ContributionResult =
  | { kind: 'ACCEPTED'; operationId: string; replayed: boolean }
  | { kind: 'STALE' }
  | { kind: 'STOPPED' }
  | { kind: 'SKILL_SELECTION_REQUIRED' }
  | { kind: 'NOT_READY'; title: string }
  | { kind: 'NOT_ACCESSIBLE' }
  | { kind: 'IDEMPOTENCY_CONFLICT' }
  | { kind: 'SIGNED_OUT' }
  | { kind: 'INVALID' }
  | { kind: 'UNAVAILABLE'; retryable: boolean };

const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
export const isIdempotencyKey = (value: string): boolean => uuidPattern.test(value);

export const newIdempotencyKey = (): string => crypto.randomUUID();

// The published contribution body has no locale field, so the selected locale rides a header: a supported locale as
// its language-region tag (for example hi-IN), or nothing when the locale is not one the platform supports.
export function localeHeader(locale: string): string | null {
  const language = locale.toLowerCase().split('-')[0];
  return (supportedLocales as readonly string[]).includes(language) ? `${language}-IN` : null;
}

export function contributionPath(relationshipId: string): string {
  return `/api/conversations/${encodeURIComponent(relationshipId)}/contributions`;
}

export async function sha256Hex(value: string): Promise<string> {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value));
  return Array.from(new Uint8Array(bytes), (byte) => byte.toString(16).padStart(2, '0')).join('');
}

// The wire body of the neutral route. The envelope's subject rides as the context hint's reference and the expected
// source version; the Idempotency-Key and the locale are headers, not body fields.
export async function buildContributionBody(
  envelope: InteractionEnvelope,
  digest: (value: string) => Promise<string> = sha256Hex
): Promise<Record<string, unknown>> {
  const payload = envelope.contributionKind === 'TEXT' ? envelope.text : envelope.acceptedVoiceContributionReference;
  return {
    schemaVersion: '1.0',
    contributionKind: envelope.contributionKind,
    ...(envelope.contributionKind === 'TEXT'
      ? { text: envelope.text }
      : { acceptedVoiceContributionReference: envelope.acceptedVoiceContributionReference }),
    ...(envelope.contextKey
      ? { contextHint: { contextKey: envelope.contextKey, subjectReference: envelope.subject.subjectId } }
      : {}),
    contextVersion: envelope.contextVersion,
    expectedSourceVersion: envelope.subject.subjectVersion,
    payloadDigest: await digest(payload ?? ''),
  };
}

// The server answers `context_stale`, `stop_active`, `not_accessible`, `idempotency_conflict` (mapped) and
// CONVERSATION_SKILL_SELECTION_REQUIRED (raw); the web proxy may pass either spelling, so both are read.
export function classifyContributionProblem(status: number, code: unknown, title?: unknown): ContributionResult {
  const text = typeof code === 'string' ? code : '';
  // WC235-R001: a not-ready relationship answers 409 with the next step in business language.
  if (status === 409 && text === 'source_version_conflict' && typeof title === 'string' && title)
    return { kind: 'NOT_READY', title };
  if (status === 401) return { kind: 'SIGNED_OUT' };
  if (status === 423 || text === 'CONVERSATION_STOPPED' || text === 'stop_active') return { kind: 'STOPPED' };
  if (text === 'CONVERSATION_SKILL_SELECTION_REQUIRED' || text === 'context_ambiguous')
    return { kind: 'SKILL_SELECTION_REQUIRED' };
  if (text === 'CONVERSATION_CONTEXT_STALE' || text === 'context_stale') return { kind: 'STALE' };
  if (text === 'CONVERSATION_IDEMPOTENCY_CONFLICT' || text === 'idempotency_conflict')
    return { kind: 'IDEMPOTENCY_CONFLICT' };
  if (status === 404 || text === 'CONVERSATION_NOT_ACCESSIBLE' || text === 'not_accessible')
    return { kind: 'NOT_ACCESSIBLE' };
  if (status === 400) return { kind: 'INVALID' };
  return { kind: 'UNAVAILABLE', retryable: status >= 500 || status === 0 };
}

export async function submitContribution(
  envelope: InteractionEnvelope,
  options: { fetcher?: typeof fetch; digest?: (value: string) => Promise<string> } = {}
): Promise<ContributionResult> {
  if (!isIdempotencyKey(envelope.idempotencyKey)) return { kind: 'INVALID' };
  const fetcher = options.fetcher ?? fetch;
  let response: Response;
  try {
    response = await fetcher(contributionPath(envelope.relationshipId), {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Idempotency-Key': envelope.idempotencyKey,
        ...(localeHeader(envelope.locale) ? { 'X-Customer-Locale': localeHeader(envelope.locale) as string } : {}),
      },
      body: JSON.stringify(await buildContributionBody(envelope, options.digest)),
      cache: 'no-store',
    });
  } catch {
    return { kind: 'UNAVAILABLE', retryable: true };
  }
  const json = (await response.json().catch(() => null)) as Record<string, unknown> | null;
  if (response.status === 200 || response.status === 202) {
    const operationId = json && typeof json.operationId === 'string' ? json.operationId : '';
    if (!operationId) return { kind: 'UNAVAILABLE', retryable: false };
    return { kind: 'ACCEPTED', operationId, replayed: response.status === 200 };
  }
  return classifyContributionProblem(response.status, json?.code, json?.title);
}
