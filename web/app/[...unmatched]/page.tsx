// Implements: work-contracts/WC-221-ai-native-trial-recovery.md A-10 (unknown addresses answer HTTP 404)
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { notFound } from 'next/navigation';

// The sign-in dialog slot answers every address, so without a page of its own an unknown address was drawn as "Page not found" with
// HTTP 200. This page owns the leftover addresses and throws the framework's not-found, which sends the 404 status and draws app/not-found.tsx.
export default function UnmatchedRoute(): never {
  notFound();
}
