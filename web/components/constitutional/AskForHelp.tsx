'use client';

import { LifeBuoy } from 'lucide-react';
import { useState } from 'react';

interface AskForHelpProps {
  relationshipId: string | null;
}

// A structured control, like Emergency Stop: it works whatever the conversation allowance, makes no model call, lifts no limit and authorises no work. It does not promise that a
// person will respond; it records an urgent alert in the account.
export function AskForHelp({ relationshipId }: AskForHelpProps) {
  const [status, setStatus] = useState<'idle' | 'sending' | 'sent' | 'failed'>('idle');
  const ready = Boolean(relationshipId);

  async function ask() {
    if (!ready || !relationshipId) return;
    setStatus('sending');
    try {
      const response = await fetch('/api/escalation', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ relationshipId }),
      });
      setStatus(response.ok ? 'sent' : 'failed');
    } catch {
      setStatus('failed');
    }
  }

  if (!ready) return null;
  const message =
    status === 'sending'
      ? 'Sending…'
      : status === 'sent'
        ? 'Help request recorded'
        : status === 'failed'
          ? 'Not recorded. Try again.'
          : 'Ask for help';

  return (
    <div className="stop-control" aria-live="polite" data-state={status}>
      <button type="button" onClick={ask} disabled={status === 'sending' || status === 'sent'}>
        <LifeBuoy aria-hidden="true" size={16} />
        {message}
      </button>
    </div>
  );
}
