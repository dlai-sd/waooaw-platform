'use client';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R008
// Constitutional basis: C-023, C-049, C-059, C-063

import { useRef, useState } from 'react';
import { longDate } from '@/lib/api/billing-format';
import styles from './billing.module.css';

interface Props {
  relationshipId: string;
  windowState: 'NOT_APPLICABLE' | 'OPEN' | 'CLOSED';
  availableUntil: string | null;
  exportWindowDays: number;
}

interface Receipt {
  status: string;
  downloadUrl: string;
  exportAvailableUntil: string | null;
}

/** The evidence of a Hire that is ending or ended: available for the policy's window after service ends, refused after. */
export function ExportPanel({ relationshipId, windowState, availableUntil, exportWindowDays }: Props) {
  const key = useRef(crypto.randomUUID());
  const [busy, setBusy] = useState(false);
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [closed, setClosed] = useState(windowState === 'CLOSED');
  const [error, setError] = useState<string | null>(null);

  if (windowState === 'NOT_APPLICABLE') return null;
  if (closed)
    return (
      <output>
        The {exportWindowDays} days to export the evidence of this Hire ended on {longDate(availableUntil)}, so it can
        no longer be exported.
      </output>
    );

  async function request() {
    setBusy(true);
    setError(null);
    const response = await fetch(`/api/billing/relationships/${encodeURIComponent(relationshipId)}/evidence-export`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key.current },
      body: JSON.stringify({ purpose: null }),
      cache: 'no-store',
    }).catch(() => null);
    const payload: unknown = await response?.json().catch(() => null);
    setBusy(false);
    if (response?.status === 410) {
      setClosed(true);
      return;
    }
    const made = payload as Partial<Receipt> | null;
    if (!response?.ok || !made || typeof made.downloadUrl !== 'string') {
      setError('The export could not be prepared. Nothing was changed. Please try again.');
      return;
    }
    setReceipt({
      status: String(made.status),
      downloadUrl: made.downloadUrl,
      exportAvailableUntil: made.exportAvailableUntil ?? null,
    });
  }

  return (
    <section className={styles.panel} aria-label="Export your evidence">
      <p>
        You can export the evidence of this Hire for {exportWindowDays} days after it ends, until{' '}
        {longDate(availableUntil)}.
      </p>
      {receipt ? (
        <p>
          <a download={`waooaw-evidence-${relationshipId}.json`} href={receipt.downloadUrl}>
            Download your evidence export
          </a>
          <span className={styles.muted}> (this link works for a short time; ask again for a new one)</span>
        </p>
      ) : (
        <button disabled={busy} onClick={request} type="button">
          {busy ? 'Preparing...' : 'Export my evidence'}
        </button>
      )}
      {error ? <p role="alert">{error}</p> : null}
    </section>
  );
}
