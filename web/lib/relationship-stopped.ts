// Implements: work-contracts/WC-221-ai-native-trial-recovery.md R2-17 (the header stop control follows a relationship already stopped)
// Constitutional basis: C-001 (Human Override), C-049 (Honest Limitation)

export const RELATIONSHIP_STOPPED = 'waooaw:relationship-stopped';

const stopped = new Set<string>();

// Said by whoever learns a relationship is stopped: the stop control itself after a stop, and a page that was loaded with the
// relationship already stopped. A page also asks to be remembered, so a control mounted after the page still knows.
export function announceStopped(relationshipId: string, remember = true): void {
  if (remember) stopped.add(relationshipId);
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent(RELATIONSHIP_STOPPED, { detail: { relationshipId } }));
  }
}

export const knownStopped = (relationshipId: string | null | undefined): boolean =>
  Boolean(relationshipId) && stopped.has(relationshipId as string);
