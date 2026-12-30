'use client';

import { useCallback, useEffect, useState } from 'react';

type Action = 'GRANT' | 'PAUSE' | 'RESUME' | 'REVOKE';
type Status = {
  state: 'NOT_GRANTED' | 'ACTIVE' | 'PAUSED' | 'REVOKED';
  revision: number;
  allowed: Action[];
};

const sentences: Record<Status['state'], string> = {
  NOT_GRANTED: 'Your professional waits for you. It does not start reasoning on its own.',
  ACTIVE:
    'Your professional may start reasoning on its own when something new happens. It can read and suggest; it cannot publish, spend or approve anything.',
  PAUSED: 'Working on its own is paused. Stop, safety and account processing still run.',
  REVOKED: 'Working on its own is switched off. You can allow it again at any time.',
};

const revisionLabel = 'Authority revision:';

const labels: Record<Action, string> = {
  GRANT: 'Allow it to work on its own',
  PAUSE: 'Pause working on its own',
  RESUME: 'Resume working on its own',
  REVOKE: 'Switch off working on its own',
};

export function DelegatedAutonomyControl({
  relationshipId,
}: {
  relationshipId: string;
}) {
  const root = `/api/relationships/${encodeURIComponent(relationshipId)}/delegated-autonomy`;
  const [status, setStatus] = useState<Status | null>(null);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const response = await fetch(root, { cache: 'no-store' });
      setStatus(response.ok ? ((await response.json()) as Status) : null);
    } catch {
      setStatus(null);
    }
  }, [root]);

  useEffect(() => {
    void load();
  }, [load]);

  async function change(action: Action) {
    setBusy(true);
    setMessage('');
    const response = await fetch(root, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action }),
    });
    if (response.ok) setStatus((await response.json()) as Status);
    else setMessage('That change could not be made. Nothing was changed.');
    setBusy(false);
  }

  if (!status) return null;
  return (
    <section className="delegated-autonomy" aria-labelledby="delegated-autonomy-title">
      <h2 id="delegated-autonomy-title">Working on its own</h2>
      <p>{sentences[status.state]}</p>
      {typeof status.revision === 'number' ? (
        <p className="xp-note">
          {revisionLabel} <bdi>{status.revision}</bdi>
        </p>
      ) : null}
      <div className="decision-actions">
        {status.allowed.map((action) => (
          <button key={action} type="button" disabled={busy} onClick={() => void change(action)}>
            {labels[action]}
          </button>
        ))}
      </div>
      {message && <output>{message}</output>}
    </section>
  );
}
