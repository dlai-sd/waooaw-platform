// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows C-03, G-16
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { conversationProblemOf, readConversationProblem, REQUEST_REFUSED_CODE, UNKNOWN_OUTCOME_TITLE } from './problem';

describe('the problem a failed send comes back with', () => {
  it('treats a refusal as final, even if it names a wait', () => {
    const problem = conversationProblemOf(409, {
      code: REQUEST_REFUSED_CODE,
      title: 'This message could not be saved.',
      correlationId: 'ref-1',
      retryAfterSeconds: 30,
    });

    expect(problem).toMatchObject({
      title: 'This message could not be saved.',
      correlationId: 'ref-1',
      retryable: false,
    });
  });

  it('treats an outage that names a wait as transient and rounds the wait up', () => {
    expect(conversationProblemOf(503, { title: 'Try later.', retryAfterSeconds: 29.2 })).toMatchObject({
      retryable: true,
      retryAfterSeconds: 30,
    });
    expect(conversationProblemOf(503, {})).toMatchObject({ retryable: true, retryAfterSeconds: undefined });
    expect(conversationProblemOf(429, {}).retryable).toBe(true);
    expect(conversationProblemOf(408, {}).retryable).toBe(true);
  });

  it('does not offer a retry for any other refusal', () => {
    expect(conversationProblemOf(409, { title: 'Enable a skill first.' }).retryable).toBe(false);
    expect(conversationProblemOf(400, { title: 'Invalid.' }).retryable).toBe(false);
  });

  it('falls back to the plain unknown-outcome title when the body has none', async () => {
    expect(conversationProblemOf(503, 'not an object').title).toBe(UNKNOWN_OUTCOME_TITLE);
    const response = { status: 502, json: async () => Promise.reject(new Error('not json')) } as unknown as Response;

    await expect(readConversationProblem(response)).resolves.toMatchObject({
      status: 502,
      title: UNKNOWN_OUTCOME_TITLE,
      retryable: true,
    });
  });
});
