'use client';

import { CircleStop } from 'lucide-react';
import { useState } from 'react';

interface EmergencyStopProps {
  contractId: string | null;
  activeSessionIds: string[];
}

export function EmergencyStop({ contractId, activeSessionIds }: EmergencyStopProps) {
  const [status, setStatus] = useState<'idle' | 'stopping' | 'confirmed' | 'failed'>('idle');
  const ready = Boolean(contractId);

  async function stop() {
    if (!ready || !contractId) return;
    setStatus('stopping');
    try {
      const response = await fetch('/api/emergency-stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          contractId,
          ...(activeSessionIds.length > 0 ? { activeSessionIds } : {}),
        }),
      });
      if (response.ok) {
        setStatus('confirmed');
        window.dispatchEvent(
          new CustomEvent('waooaw:relationship-stopped', {
            detail: { relationshipId: contractId },
          })
        );
      } else {
        setStatus('failed');
      }
    } catch {
      setStatus('failed');
    }
  }

  const message = ready
    ? status === 'stopping'
      ? 'Stopping active work…'
      : status === 'confirmed'
        ? 'Emergency Stop confirmed'
        : status === 'failed'
          ? 'Stop not confirmed. Try again.'
          : 'Emergency Stop'
    : 'No active work to stop';

  return (
    <div className="stop-control" aria-live="polite" data-state={status}>
      <button
        type="button"
        aria-label={ready && status === 'idle' ? 'Stop all agent work now' : message}
        onClick={stop}
        disabled={!ready || status === 'stopping' || status === 'confirmed'}
      >
        <CircleStop aria-hidden="true" size={16} />
        {message}
      </button>
    </div>
  );
}
