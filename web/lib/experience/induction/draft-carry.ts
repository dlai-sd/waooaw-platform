// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04 (M02-A05-03)
// Constitutional basis: C-059, C-063

// The one thing carried by copying: the owner's own unsent words. The trial relationship named by the existing trial-hire link keeps
// its draft key; the hire's key receives the text once, and only when the hire has no draft of its own. Ids are never merged.

export const conversationDraftKey = (relationshipId: string) => `waooaw:conversation:${relationshipId}:draft`;
export const draftCarriedEvent = 'waooaw:draft-carried';

export function carryTrialDraft(
  trialRelationshipId: string | null | undefined,
  hireRelationshipId: string,
  storage: Pick<Storage, 'getItem' | 'setItem' | 'removeItem'> = localStorage
): boolean {
  if (!trialRelationshipId || trialRelationshipId === hireRelationshipId) return false;
  const carried = storage.getItem(conversationDraftKey(trialRelationshipId));
  if (!carried?.trim() || storage.getItem(conversationDraftKey(hireRelationshipId))) return false;
  storage.setItem(conversationDraftKey(hireRelationshipId), carried);
  storage.removeItem(conversationDraftKey(trialRelationshipId));
  return true;
}
