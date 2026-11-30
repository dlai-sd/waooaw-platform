'use client';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012
// Constitutional basis: C-007, C-023, C-049, C-059, C-063, C-088

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { StepUpCommand } from '@/components/admin/StepUpCommand';
import { formatPaise, formatWhen, founderProblemText, isStepUpProblem, type MoneyDiscrepancy } from '@/lib/api/founder';
import { founderCall } from '@/lib/api/founder-client';

type Props = { discrepancies: MoneyDiscrepancy[]; chargesBlocked: boolean };

const kindText: Record<string, string> = {
  PAYMENT_WITHOUT_INVOICE: 'A payment was taken but no tax invoice exists for it',
  INVOICE_WITHOUT_PAYMENT: 'A tax invoice exists but the provider shows no payment for it',
  AMOUNT_MISMATCH: 'The provider and the document disagree on the amount',
  REFUND_WITHOUT_CREDIT_NOTE: 'A refund was paid but no credit note exists for it',
  CREDIT_NOTE_WITHOUT_REFUND: 'A credit note exists but the provider shows no refund for it',
};

const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

// A discrepancy blocks every new charge until the Founder resolves it with evidence; a later clean run never clears it.
export function DiscrepancyList({ discrepancies, chargesBlocked }: Props) {
  const router = useRouter();
  const [evidence, setEvidence] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ kind: 'success' | 'error'; text: string } | null>(null);
  const [stepUp, setStepUp] = useState(false);
  const open = discrepancies.filter((item) => item.resolvedAt === null);

  async function resolve(id: string) {
    const evidenceId = (evidence[id] ?? '').trim();
    if (!uuidPattern.test(evidenceId)) {
      setMessage({ kind: 'error', text: 'Paste the evidence id (a UUID) that shows how this was settled.' });
      return;
    }
    setBusy(true);
    setMessage(null);
    const result = await founderCall('POST', `money/discrepancies/${id}/resolve`, {
      schemaVersion: '1.0',
      evidenceId,
    });
    setBusy(false);
    if (result.ok) {
      setStepUp(false);
      setMessage({ kind: 'success', text: 'Resolved. New charges are allowed again once none is left open.' });
      router.refresh();
      return;
    }
    setStepUp(isStepUpProblem(result.problem));
    setMessage({ kind: 'error', text: founderProblemText(result.problem) });
  }

  return (
    <section aria-label="Money discrepancies" className="workbench-section" id="discrepancies">
      <h2>Discrepancies</h2>
      {chargesBlocked ? (
        <p className="workbench-message workbench-message-error" role="alert">
          <strong>New charges are blocked.</strong> {open.length} discrepancy{open.length === 1 ? '' : ' discrepancies'}{' '}
          between the books and the payment provider must be resolved first.
        </p>
      ) : (
        <p className="workbench-hint">No open discrepancy. New charges are not held up by the books.</p>
      )}
      {open.length > 0 ? (
        <>
          <p className="workbench-hint">
            To resolve one: find the payment or refund at the provider and the document here, correct the books with a
            new document if needed, then paste the evidence id of that record. Resolving needs a fresh sign-in.
          </p>
          <ul className="portal-list">
            {open.map((item) => (
              <li className="portal-list-item" key={item.discrepancyId}>
                <div>
                  <p>
                    <strong>{kindText[item.kind] ?? item.kind}</strong>
                  </p>
                  <p>
                    Reference {item.reference}. Expected {formatPaise(item.expectedPaise)}, found{' '}
                    {formatPaise(item.observedPaise)}. Found {formatWhen(item.detectedAt)}.
                  </p>
                  <label htmlFor={`evidence-${item.discrepancyId}`}>Evidence id</label>
                  <input
                    id={`evidence-${item.discrepancyId}`}
                    onChange={(event) => setEvidence({ ...evidence, [item.discrepancyId]: event.target.value })}
                    type="text"
                    value={evidence[item.discrepancyId] ?? ''}
                  />
                  <button
                    className="secondary-link"
                    disabled={busy}
                    onClick={() => void resolve(item.discrepancyId)}
                    type="button"
                  >
                    Resolve with evidence
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </>
      ) : null}
      {message ? (
        <p
          aria-live={message.kind === 'error' ? 'assertive' : 'polite'}
          className={`workbench-message workbench-message-${message.kind}`}
          role={message.kind === 'error' ? 'alert' : 'status'}
        >
          <strong>{message.kind === 'error' ? 'Error:' : 'Done:'}</strong> {message.text}
        </p>
      ) : null}
      {stepUp ? <StepUpCommand /> : null}
    </section>
  );
}
