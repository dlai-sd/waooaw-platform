// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import type { PuzzleLink } from './declaration';

export type Road = { from: string; to: string; reason: string };

// A found piece glows and a dotted road runs to it from the piece that led to it: a landed piece first, then any linked piece.
export function roadsFor(found: readonly string[], landed: readonly string[], links: readonly PuzzleLink[]): Road[] {
  const roads: Road[] = [];
  for (const id of found) {
    const touching = links.filter((link) => link.from === id || link.to === id);
    const other = (link: PuzzleLink) => (link.from === id ? link.to : link.from);
    const chosen =
      touching.find((link) => landed.includes(other(link))) ?? touching.find((link) => !found.includes(other(link)));
    if (chosen) roads.push({ from: other(chosen), to: id, reason: chosen.reason });
  }
  return roads;
}
