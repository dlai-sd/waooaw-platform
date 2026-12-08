'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R006, WC205-R008
// Constitutional basis: C-026, C-059
// How many social accounts the customer has connected, read the way the Connect accounts section reads them. Null until
// known, and null again if the customer is not signed in as a customer yet.

import { useEffect, useState } from 'react';
import { connectionCall } from '@/lib/provider-connections-call';
import type { ProviderConnection } from '@/lib/provider-connections-client';

export function useConnectedAccounts(): number | null {
  const [count, setCount] = useState<number | null>(null);
  useEffect(() => {
    let live = true;
    connectionCall<ProviderConnection[]>('GET', '')
      .then((result) => {
        if (live && result.ok && Array.isArray(result.data))
          setCount(result.data.filter((item) => item.status === 'CONNECTED' || item.status === 'EXPIRING').length);
      })
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);
  return count;
}
