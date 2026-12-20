'use client';

import { CircleStop } from 'lucide-react';
import { useEffect, useState } from 'react';
import { RELATIONSHIP_STOPPED, announceStopped, knownStopped } from '@/lib/relationship-stopped';

interface EmergencyStopProps {
  contractId: string | null;
  activeSessionIds: string[];
}

export function EmergencyStop({ contractId, activeSessionIds }: EmergencyStopProps) {
  const [status, setStatus] = useState<'idle' | 'stopping' | 'confirmed' | 'failed'>('idle');
  const ready = Boolean(contractId);

  // A relationship that was already stopped when the page loaded shows the same confirmed state as one stopped here.
  useEffect(() => {
    if (knownStopped(contractId)) setStatus('confirmed');
    const onStopped = (event: Event) => {
      if ((event as CustomEvent<{ relationshipId?: string }>).detail?.relationshipId === contractId)
        setStatus('confirmed');
    };
    window.addEventListener(RELATIONSHIP_STOPPED, onStopped);
    return () => window.removeEventListener(RELATIONSHIP_STOPPED, onStopped);
  }, [contractId]);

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
        announceStopped(contractId, false);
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
