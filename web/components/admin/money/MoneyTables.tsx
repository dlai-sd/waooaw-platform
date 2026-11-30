// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012
// Constitutional basis: C-007, C-023, C-049, C-059, C-088

import Link from 'next/link';
import { formatPaise, formatWhen, type RefundRequest, type TaxDocument } from '@/lib/api/founder';

const refundStatusText: Record<string, string> = {
  PENDING_PROVIDER: 'Waiting to be sent to the provider',
  FAILED_RETRYABLE: 'Sending failed, will retry',
  DISPATCHED: 'Sent to the provider',
  NOT_PAYABLE: 'Nothing to pay back',
  REFUND_DUE: 'Payment taken but the hire was not completed: refund due',
  REFUNDED: 'Refunded',
};

export function RefundTable({ refunds }: { refunds: RefundRequest[] }) {
  return (
    <section aria-label="Refunds" className="workbench-section" id="refunds">
      <h2>Refunds</h2>
      {refunds.length === 0 ? (
        <p className="workbench-hint">No refund has been requested.</p>
      ) : (
        <table aria-label="Refunds">
          <thead>
            <tr>
              <th scope="col">When</th>
              <th scope="col">Amount</th>
              <th scope="col">State</th>
              <th scope="col">Reference</th>
              <th scope="col">Hire</th>
            </tr>
          </thead>
          <tbody>
            {refunds.map((refund) => (
              <tr key={`${refund.kind}-${refund.reference}`}>
                <td>{formatWhen(refund.at)}</td>
                <td>{formatPaise(refund.amountPaise)}</td>
                <td>
                  {refund.open ? <strong>Open: </strong> : null}
                  {refundStatusText[refund.status] ?? refund.status}
                </td>
                <td>{refund.reference}</td>
                <td>
                  {refund.relationshipId ? (
                    <Link className="secondary-link" href={`/admin/sales/${refund.relationshipId}`}>
                      Open the hire
                    </Link>
                  ) : (
                    'Not linked yet'
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

export function TaxDocumentTable({ documents }: { documents: TaxDocument[] }) {
  const notes = documents.filter((document) => document.documentKind === 'CREDIT_NOTE');
  return (
    <section aria-label="Tax documents" className="workbench-section" id="tax-documents">
      <h2>Tax documents</h2>
      <p className="workbench-hint">
        {documents.length - notes.length} tax invoices and {notes.length} credit notes in the latest {documents.length}{' '}
        documents. A document is never edited: a correction is a new document.
      </p>
      {documents.length === 0 ? (
        <p className="workbench-hint">No tax document has been issued.</p>
      ) : (
        <table aria-label="Tax documents">
          <thead>
            <tr>
              <th scope="col">Number</th>
              <th scope="col">Kind</th>
              <th scope="col">Issued</th>
              <th scope="col">Billed to</th>
              <th scope="col">Total</th>
            </tr>
          </thead>
          <tbody>
            {documents.map((document) => (
              <tr key={document.documentId}>
                <th scope="row">{document.documentNumber}</th>
                <td>{document.documentKind === 'CREDIT_NOTE' ? 'Credit note' : 'Tax invoice'}</td>
                <td>{formatWhen(document.issuedAt)}</td>
                <td>{document.billTo?.legalName ?? document.billTo?.name ?? 'Not recorded'}</td>
                <td>{formatPaise(document.totalPaise)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
