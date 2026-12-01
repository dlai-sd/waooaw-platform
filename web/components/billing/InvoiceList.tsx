// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R007
// Constitutional basis: C-023, C-059, C-063, C-088

import { documentTitle, longDate, rupees } from '@/lib/api/billing-format';
import type { BillingDocument } from '@/lib/api/billing-types';
import styles from './billing.module.css';

/** The customer's GST tax invoices and credit notes (a refund or credit shows here as a credit note), each opened in the browser, where it can be printed or saved as a PDF. */
export function InvoiceList({ documents, available }: { documents: BillingDocument[]; available: boolean }) {
  if (!available)
    return (
      <output>Your invoices could not be loaded just now. They are safe; please refresh this page in a moment.</output>
    );
  if (documents.length === 0) return <p>No invoices yet. A GST tax invoice appears here for every payment you make.</p>;
  const numbers = new Map(documents.map((item) => [item.documentId, item.documentNumber]));
  return (
    <table className={styles.table}>
      <caption className="visually-hidden">Your GST tax invoices and credit notes</caption>
      <thead>
        <tr>
          <th scope="col">Date</th>
          <th scope="col">Document</th>
          <th scope="col">Number</th>
          <th scope="col">Amount (GST included)</th>
          <th scope="col">Open</th>
        </tr>
      </thead>
      <tbody>
        {documents.map((item) => (
          <tr key={item.documentId}>
            <td>{longDate(item.issuedAt)}</td>
            <td>
              {documentTitle(item)}
              {item.originalDocumentId && numbers.has(item.originalDocumentId) ? (
                <span className={styles.muted}> against {numbers.get(item.originalDocumentId)}</span>
              ) : null}
            </td>
            <td>{item.documentNumber}</td>
            <td>
              {item.documentKind === 'CREDIT_NOTE' ? `Credit ${rupees(item.totalPaise)}` : rupees(item.totalPaise)}
            </td>
            <td>
              <a
                href={`/api/billing/documents/${encodeURIComponent(item.documentId)}`}
                rel="noreferrer"
                target="_blank"
              >
                Open {item.documentNumber}
              </a>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
