// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows C-03, C-05, G-16
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Reads the Business Platform problem body (code, title, retryAfterSeconds, correlationId) so the page can say, in plain words,
// whether a failed send may be tried again. A refusal is final; only an outage that names a wait, or a timeout, is transient.
'use client';

export const REQUEST_REFUSED_CODE = 'CONVERSATION_REQUEST_REFUSED';

export const UNKNOWN_OUTCOME_TITLE = 'The conversation outcome is unknown. Reconnect before retrying.';

export interface ConversationProblem {
  title: string;
  status: number;
  code?: string;
  correlationId?: string;
  retryAfterSeconds?: number;
  /** False for a refusal: the same message would be refused again, so the page offers an edit, not a retry. */
  retryable: boolean;
}

export function conversationProblemOf(
  status: number,
  body: unknown,
  fallbackTitle: string = UNKNOWN_OUTCOME_TITLE
): ConversationProblem {
  const fields = (typeof body === 'object' && body !== null ? body : {}) as Record<string, unknown>;
  const title = typeof fields.title === 'string' && fields.title.trim() ? fields.title : fallbackTitle;
  const code = typeof fields.code === 'string' ? fields.code : undefined;
  const correlationId = typeof fields.correlationId === 'string' ? fields.correlationId : undefined;
  const wait = Number(fields.retryAfterSeconds);
  const retryAfterSeconds = Number.isFinite(wait) && wait > 0 ? Math.ceil(wait) : undefined;
  const transient = retryAfterSeconds !== undefined || status >= 500 || status === 408 || status === 429;
  return {
    title,
    status,
    code,
    correlationId,
    retryAfterSeconds,
    retryable: code !== REQUEST_REFUSED_CODE && transient,
  };
}

export async function readConversationProblem(
  response: Response,
  fallbackTitle: string = UNKNOWN_OUTCOME_TITLE
): Promise<ConversationProblem> {
  const body = await response.json().catch(() => undefined);
  return conversationProblemOf(response.status, body, fallbackTitle);
}
