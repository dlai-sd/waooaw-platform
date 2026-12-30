// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S10 (WC232-R010; J06-01, J06-02, M04-A06)
// Constitutional basis: C-023, C-059, C-063

import {
  newIdempotencyKey,
  submitContribution,
  type ContributionResult,
  type InteractionEnvelope,
} from '@/lib/experience/envelope';
import type { RealWorkArtifactItem } from '@/lib/api/real-work-types';

export const MAX_FEEDBACK_LENGTH = 2000;

export type FeedbackInput = {
  relationshipId: string;
  item: RealWorkArtifactItem;
  contextVersion: string;
  feedback: string;
  idempotencyKey?: string;
  locale?: string;
};

// Feedback is a conversation contribution bound to the exact artifact id and version it is about. It is a request for a
// revision and nothing else: it never calls a decision command, so no wording of it can approve or confirm scope.
export function feedbackEnvelope(input: FeedbackInput): InteractionEnvelope {
  const { artifact } = input.item;
  return {
    relationshipId: input.relationshipId,
    subject: { subjectId: artifact.artifactId, subjectVersion: String(artifact.version) },
    contextVersion: input.contextVersion,
    idempotencyKey: input.idempotencyKey ?? newIdempotencyKey(),
    locale: input.locale ?? 'en',
    contributionKind: 'TEXT',
    text: `Revision request for ${artifact.artifactType} version ${artifact.version} (digest ${artifact.digest.slice(0, 12)}): ${input.feedback.trim()}`,
  };
}

export type FeedbackOutcome =
  | { kind: 'EMPTY' }
  | { kind: 'TOO_LONG' }
  | { kind: 'SUPERSEDED' }
  | { kind: 'SENT'; result: ContributionResult };

// A revision is requested only of a version that is still current; an older one is answered without sending.
export async function requestRevision(
  input: FeedbackInput,
  options: { fetcher?: typeof fetch; digest?: (value: string) => Promise<string> } = {}
): Promise<FeedbackOutcome> {
  const feedback = input.feedback.trim();
  if (!feedback) return { kind: 'EMPTY' };
  if (feedback.length > MAX_FEEDBACK_LENGTH) return { kind: 'TOO_LONG' };
  if (input.item.artifact.status === 'SUPERSEDED') return { kind: 'SUPERSEDED' };
  return { kind: 'SENT', result: await submitContribution(feedbackEnvelope(input), options) };
}

// A revision stays pending until a newer version of the artifact appears; nothing replaces the shown one before that.
export const revisionPending = (requestedOnDigest: string, currentDigest: string): boolean =>
  requestedOnDigest === currentDigest;
