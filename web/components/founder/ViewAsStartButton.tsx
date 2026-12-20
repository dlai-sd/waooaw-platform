'use client';

// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import { useState } from 'react';
import { VIEW_AS_LANDING } from '@/lib/view-as';

export function ViewAsStartButton({ registrationId, label }: { registrationId: string; label: string }) {
  const [state, setState] = useState<'idle' | 'starting' | 'failed'>('idle');

  async function start() {
    setState('starting');
    try {
      const response = await fetch('/api/view-as', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ registrationId, label }),
      });
      if (!response.ok) {
        setState('failed');
        return;
      }
      window.location.assign(VIEW_AS_LANDING);
    } catch {
      setState('failed');
    }
  }

  return (
    <>
      <button className="secondary-command" disabled={state === 'starting'} onClick={start} type="button">
        {state === 'starting' ? 'Starting' : 'View as customer'}
      </button>
      {state === 'failed' ? <span role="alert"> The view did not start. Check the switch and try again.</span> : null}
    </>
  );
}
