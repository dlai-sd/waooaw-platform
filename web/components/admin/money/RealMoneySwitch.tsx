'use client';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012, WC186-R015
// Constitutional basis: C-007, C-023, C-049, C-059, C-063, C-088

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { StepUpCommand } from '@/components/admin/StepUpCommand';
import { formatWhen, founderProblemText, isStepUpProblem, type MoneyOverview } from '@/lib/api/founder';
import { founderCall } from '@/lib/api/founder-client';
import { stepUpSignedInText, useResumeAfterStepUp } from '@/lib/step-up-resume';

type Props = { gate: MoneyOverview['gate'] };

const stepUpKey = 'founder.money-gate';

// The real-money switch. Turning it ON is possible only in Production in LIVE mode, with a written reason and a fresh
// sign-in (the Business Platform and the billing owner each check that again); turning it OFF is one press with no
// sign-in. Everywhere else the control is shown disabled with the reason, so nobody wonders why it does nothing.
export function RealMoneySwitch({ gate }: Props) {
  const router = useRouter();
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ kind: 'success' | 'error'; text: string } | null>(null);
  const [stepUp, setStepUp] = useState(false);
  const [signedIn, setSignedIn] = useState(false);

  // After the fresh sign-in only the reason comes back; turning money on is pressed again on purpose.
  useResumeAfterStepUp<{ reason?: unknown }>(stepUpKey, (payload) => {
    if (typeof payload.reason === 'string') setReason(payload.reason);
    setSignedIn(true);
  });

  async function change(enabled: boolean) {
    const written = reason.trim();
    if (enabled && written === '') {
      setMessage({ kind: 'error', text: 'Write your reason first. It is kept with your name and the time.' });
      return;
    }
    setBusy(true);
    setSignedIn(false);
    setMessage(null);
    const result = await founderCall('POST', 'money/gate', {
      schemaVersion: '1.0',
      enabled,
      reason: written === '' ? 'Turned off by the Founder' : written,
    });
    setBusy(false);
    if (result.ok) {
      setStepUp(false);
      setMessage({ kind: 'success', text: enabled ? 'Real money is now ON.' : 'Real money is now OFF.' });
      router.refresh();
      return;
    }
    setStepUp(isStepUpProblem(result.problem));
    setMessage({ kind: 'error', text: founderProblemText(result.problem) });
  }

  return (
    <section aria-label="Real-money switch" className="workbench-section">
      <h2>Real-money switch</h2>
      <p>
        Real money is <strong>{gate.realMoneyEnabled ? 'ON' : 'OFF'}</strong> in {gate.environment} ({gate.paymentMode}{' '}
        mode).{' '}
        {gate.changedBy
          ? `Last changed by ${gate.changedBy} on ${formatWhen(gate.changedAt)}: ${gate.reason ?? 'no reason recorded'}.`
          : 'It has never been changed.'}
      </p>
      <div className="workbench-form">
        <label htmlFor="money-gate-reason">Your reason, in writing</label>
        <input id="money-gate-reason" onChange={(event) => setReason(event.target.value)} type="text" value={reason} />
        <button
          aria-describedby="money-gate-blocked"
          className="primary-command"
          disabled={busy || !gate.canTurnOn || gate.realMoneyEnabled}
          onClick={() => void change(true)}
          type="button"
        >
          Turn real money on
        </button>
        {gate.realMoneyEnabled ? (
          <button className="secondary-link" disabled={busy} onClick={() => void change(false)} type="button">
            Turn real money off now
          </button>
        ) : null}
      </div>
      {gate.canTurnOn ? (
        <p className="workbench-hint" id="money-gate-blocked">
          Turning it on needs a fresh sign-in. Turning it off needs none and takes effect at once.
        </p>
      ) : (
        <p className="workbench-hint" id="money-gate-blocked">
          Turned off here: {gate.turnOnBlockedReason ?? 'Real money cannot be turned on in this environment.'}
        </p>
      )}
      {message ? (
        <p
          aria-live={message.kind === 'error' ? 'assertive' : 'polite'}
          className={`workbench-message workbench-message-${message.kind}`}
          role={message.kind === 'error' ? 'alert' : 'status'}
        >
          <strong>{message.kind === 'error' ? 'Error:' : 'Done:'}</strong> {message.text}
        </p>
      ) : null}
      {stepUp ? <StepUpCommand payload={{ reason }} pendingKey={stepUpKey} /> : null}
      {signedIn ? <p className="workbench-hint">{stepUpSignedInText('Turn real money on')}</p> : null}
      {gate.history.length > 0 ? (
        <>
          <h3>Who changed it, and when</h3>
          <ul className="workbench-plain-list">
            {gate.history.map((change, index) => (
              <li key={`${change.changedAt}-${index}`}>
                {formatWhen(change.changedAt)}: {change.realMoneyEnabled ? 'turned ON' : 'turned OFF'} by{' '}
                {change.changedBy}
                {change.stepUp ? ' (fresh sign-in)' : ''}. {change.reason}
              </li>
            ))}
          </ul>
        </>
      ) : null}
    </section>
  );
}
