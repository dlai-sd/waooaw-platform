'use client';

// Implements: work-contracts/WC-221-ai-native-trial-recovery.md A-01
// Constitutional basis: C-059 (Implementation Traceability)

import { useEffect } from 'react';

// The tab title follows the page. The framework writes its own title after a client navigation, so the title is
// applied again whenever something else changes it.
export function DocumentTitle({ title }: { title: string | null }) {
  useEffect(() => {
    if (!title) return;
    const apply = () => {
      if (document.title !== title) document.title = title;
    };
    apply();
    const observer = new MutationObserver(apply);
    observer.observe(document.head, { childList: true, subtree: true, characterData: true });
    return () => observer.disconnect();
  }, [title]);
  return null;
}
