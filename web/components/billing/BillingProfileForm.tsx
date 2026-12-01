'use client';

// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R003
// Constitutional basis: C-023, C-049, C-059, C-088

import { useEffect, useState } from 'react';
import { gstStates } from '@/lib/gst-states';
import {
  isBillingProfileComplete,
  isBillingProfileResponse,
  type BillingProfile,
  type BillingProfileResponse,
} from '@/lib/api/billing-types';

type Status = 'loading' | 'ready' | 'saving' | 'saved' | 'error' | 'unavailable';

/**
 * The billing details a GST tax invoice is issued to. A tax invoice cannot be edited after it is issued, so a Hire is
 * not paid for until the legal name and state are saved here. The name starts as the one given at registration.
 */
export function BillingProfileForm({
  onCompleteChange,
  submitLabel = 'Save billing details',
}: {
  onCompleteChange?: (complete: boolean) => void;
  submitLabel?: string;
}) {
  const [status, setStatus] = useState<Status>('loading');
  const [message, setMessage] = useState('');
  const [legalName, setLegalName] = useState('');
  const [stateCode, setStateCode] = useState('');
  const [gstin, setGstin] = useState('');
  const [address, setAddress] = useState('');

  function load(profile: BillingProfile | null, suggestedName?: string | null) {
    setLegalName(profile?.legalName ?? suggestedName ?? '');
    setStateCode(profile?.stateCode ?? '');
    setGstin(profile?.gstin ?? '');
    setAddress(profile?.address ?? '');
  }

  // biome-ignore lint/correctness/useExhaustiveDependencies: the form loads its profile once per mount and only reports the result
  useEffect(() => {
    let current = true;
    (async () => {
      try {
        const response = await fetch('/api/billing/profile', { cache: 'no-store' });
        const body: unknown = await response.json().catch(() => null);
        if (!current) return;
        if (!response.ok || !isBillingProfileResponse(body)) throw new Error('unavailable');
        load(body.profile, body.suggestedName);
        setStatus('ready');
        onCompleteChange?.(isBillingProfileComplete(body.profile));
      } catch {
        if (!current) return;
        setStatus('unavailable');
        onCompleteChange?.(false);
      }
    })();
    return () => {
      current = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function save() {
    setStatus('saving');
    setMessage('');
    try {
      const response = await fetch('/api/billing/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          legalName: legalName.trim(),
          stateCode,
          gstin: gstin.trim() ? gstin.trim().toUpperCase() : null,
          address: address.trim() ? address.trim() : null,
        }),
      });
      const body = (await response.json().catch(() => null)) as
        | (BillingProfileResponse & { detail?: string; title?: string })
        | null;
      if (!response.ok || !body || !isBillingProfileResponse(body) || !body.profile) {
        setStatus('error');
        setMessage(body?.detail ?? body?.title ?? 'Your billing details could not be saved. Nothing was charged.');
        onCompleteChange?.(false);
        return;
      }
      load(body.profile);
      setStatus('saved');
      setMessage('Billing details saved.');
      onCompleteChange?.(isBillingProfileComplete(body.profile));
    } catch {
      setStatus('error');
      setMessage('Your billing details could not be saved. Nothing was charged.');
      onCompleteChange?.(false);
    }
  }

  if (status === 'loading') return <output>Loading your billing details…</output>;
  if (status === 'unavailable')
    return (
      <output>
        Your billing details could not be loaded just now. Please refresh this page in a moment; nothing was charged.
      </output>
    );

  return (
    <form
      className="portal-form"
      aria-label="Billing details"
      onSubmit={(event) => {
        event.preventDefault();
        void save();
      }}
    >
      <p>
        Your GST tax invoice is issued to these details and cannot be changed after it is issued. Name and state are
        required.
      </p>
      <label>
        Legal name on the invoice
        <input
          name="legalName"
          value={legalName}
          onChange={(event) => setLegalName(event.target.value)}
          required
          maxLength={200}
        />
      </label>
      <label>
        State
        <select name="stateCode" value={stateCode} onChange={(event) => setStateCode(event.target.value)} required>
          <option value="">Choose your state</option>
          {gstStates.map((state) => (
            <option key={state.code} value={state.code}>
              {state.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        GSTIN <span>(optional)</span>
        <input
          name="gstin"
          value={gstin}
          onChange={(event) => setGstin(event.target.value.toUpperCase())}
          maxLength={15}
          autoComplete="off"
        />
      </label>
      <label>
        Address <span>(optional)</span>
        <textarea name="address" value={address} onChange={(event) => setAddress(event.target.value)} maxLength={500} />
      </label>
      <button
        className="primary-command"
        disabled={status === 'saving' || !legalName.trim() || !stateCode}
        type="submit"
      >
        {status === 'saving' ? 'Saving…' : submitLabel}
      </button>
      <output>{message}</output>
    </form>
  );
}
