'use client';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R006
// Constitutional basis: C-023, C-038, C-049, C-059, C-090

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { consequenceLines, longDate, rupees } from '@/lib/api/billing-format';
import {
  type BillingPlan,
  type ChangeKind,
  type Consequence,
  type PlanChoice,
  isChangeReceipt,
  isConsequence,
} from '@/lib/api/billing-types';
import styles from './billing.module.css';

interface Props {
  relationshipId: string;
  agentName: string;
  plan: BillingPlan | null | undefined;
  paused: boolean;
  ending: boolean;
}

type Step =
  | { kind: 'closed' }
  | { kind: 'choosing-plan'; plans: PlanChoice[] }
  | { kind: 'consequence'; change: ChangeKind; target?: string; consequence: Consequence; key: string }
  | { kind: 'done'; lines: string[]; reference: string | null };

const verbs: Record<ChangeKind, string> = {
  PAUSE: 'Pause my agent',
  RESUME: 'Resume',
  TERMINATE: 'End this Hire',
  UPGRADE: 'Upgrade my plan',
  DOWNGRADE: 'Downgrade my plan',
};

async function post(path: string, body: unknown, headers: Record<string, string> = {}) {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
    cache: 'no-store',
  });
  const payload: unknown = await response.json().catch(() => null);
  return { ok: response.ok, status: response.status, payload };
}

function problemText(payload: unknown, fallback: string): string {
  if (payload && typeof payload === 'object') {
    const detail = (payload as { detail?: unknown }).detail;
    if (typeof detail === 'string' && detail) return detail;
  }
  return fallback;
}

/** Pause, resume, terminate or change plan. The consequence is shown first; only then can the customer confirm. */
export function LifecycleActions({ relationshipId, agentName, plan, paused, ending }: Props) {
  const router = useRouter();
  const [step, setStep] = useState<Step>({ kind: 'closed' });
  const [understood, setUnderstood] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const base = `/api/billing/relationships/${encodeURIComponent(relationshipId)}`;

  async function preview(change: ChangeKind, target?: string) {
    setBusy(true);
    setError(null);
    setUnderstood(false);
    const result = await post(`${base}/consequence`, { kind: change, targetPackageCode: target ?? null }).catch(
      () => null
    );
    setBusy(false);
    if (!result || !result.ok || !isConsequence(result.payload)) {
      setError(problemText(result?.payload, 'Billing did not answer. Nothing was changed. Please try again.'));
      return;
    }
    setStep({ kind: 'consequence', change, target, consequence: result.payload, key: crypto.randomUUID() });
  }

  async function choosePlan() {
    setBusy(true);
    setError(null);
    const response = await fetch(`${base}/plans`, { cache: 'no-store' }).catch(() => null);
    const payload: unknown = await response?.json().catch(() => null);
    setBusy(false);
    const plans = (payload as { plans?: PlanChoice[] } | null)?.plans;
    if (!response?.ok || !Array.isArray(plans)) {
      setError(problemText(payload, 'The available plans could not be loaded. Please try again.'));
      return;
    }
    setStep({ kind: 'choosing-plan', plans: plans.filter((item) => item.packageCode !== plan?.packageCode) });
  }

  async function confirm() {
    if (step.kind !== 'consequence' || busy) return;
    setBusy(true);
    setError(null);
    const result = await post(
      `${base}/changes`,
      { kind: step.change, targetPackageCode: step.target ?? null, acknowledged: understood },
      { 'Idempotency-Key': step.key }
    ).catch(() => null);
    setBusy(false);
    if (!result || !result.ok || !isChangeReceipt(result.payload)) {
      setError(problemText(result?.payload, 'Billing did not answer. Nothing was changed. Please try again.'));
      if (result?.status === 409) void preview(step.change, step.target);
      return;
    }
    const receipt = result.payload;
    if (receipt.blockedReason) {
      setError(receipt.blockedReason);
      return;
    }
    setStep({
      kind: 'done',
      lines: [
        `Done. ${verbs[step.change]} is recorded.`,
        ...(receipt.effectiveAt ? [`It takes effect on ${longDate(receipt.effectiveAt)}.`] : []),
        ...(receipt.creditFeePaise ? [`${rupees(receipt.creditFeePaise)} is credited to your next invoice.`] : []),
        ...(receipt.proratedFeeDifferencePaise
          ? [`${rupees(receipt.proratedFeeDifferencePaise)} is added for the days left in this period.`]
          : []),
      ],
      reference: receipt.commandId,
    });
    router.refresh();
  }

  if (step.kind === 'done')
    return (
      <section aria-label="Change recorded" aria-live="polite" className={styles.panel}>
        {step.lines.map((line) => (
          <p key={line}>{line}</p>
        ))}
        {step.reference ? <p className={styles.muted}>Reference {step.reference}</p> : null}
        <button type="button" onClick={() => setStep({ kind: 'closed' })}>
          Close
        </button>
      </section>
    );

  if (step.kind === 'choosing-plan')
    return (
      <section className={styles.panel} aria-label="Change plan">
        <fieldset className={styles.choices}>
          <legend>Choose the plan you want</legend>
          {step.plans.length === 0 ? <p>There is no other plan on offer for {agentName} right now.</p> : null}
          {step.plans.map((item) => (
            <button
              key={item.packageCode}
              type="button"
              disabled={busy}
              onClick={() =>
                preview(
                  item.priceInclGstPaise > (plan?.priceInclGstPaise ?? 0) ? 'UPGRADE' : 'DOWNGRADE',
                  item.packageCode
                )
              }
            >
              {item.displayName}: {rupees(item.priceInclGstPaise)} a month, GST included
            </button>
          ))}
        </fieldset>
        {error ? <p role="alert">{error}</p> : null}
        <button type="button" onClick={() => setStep({ kind: 'closed' })}>
          Cancel
        </button>
      </section>
    );

  if (step.kind === 'consequence') {
    const ok = step.consequence.status === 'COMPLETED' || step.consequence.status === 'PENDING';
    return (
      <section className={styles.panel} aria-label={`${verbs[step.change]}: what will happen`}>
        <h3>What will happen</h3>
        <ul>
          {consequenceLines(step.consequence).map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
        {ok ? (
          <div className={styles.confirm}>
            <label>
              <input checked={understood} onChange={(event) => setUnderstood(event.target.checked)} type="checkbox" /> I
              have read what will happen.
            </label>{' '}
            <button
              data-danger={step.change === 'TERMINATE'}
              disabled={!understood || busy}
              onClick={confirm}
              type="button"
            >
              {busy ? 'Working...' : `Confirm: ${verbs[step.change]}`}
            </button>
          </div>
        ) : null}
        {error ? <p role="alert">{error}</p> : null}
        <button type="button" onClick={() => setStep({ kind: 'closed' })}>
          {ok ? 'Do not change anything' : 'Close'}
        </button>
      </section>
    );
  }

  return (
    <div>
      <div className={styles.actions}>
        {ending ? null : paused ? (
          <button disabled={busy} onClick={() => preview('RESUME')} type="button">
            Resume
          </button>
        ) : (
          <>
            <button disabled={busy} onClick={() => preview('PAUSE')} type="button">
              Pause
            </button>
            <button disabled={busy} onClick={choosePlan} type="button">
              Change plan
            </button>
          </>
        )}
        {ending ? null : (
          <button disabled={busy} onClick={() => preview('TERMINATE')} type="button">
            End this Hire
          </button>
        )}
      </div>
      {error ? <p role="alert">{error}</p> : null}
    </div>
  );
}
