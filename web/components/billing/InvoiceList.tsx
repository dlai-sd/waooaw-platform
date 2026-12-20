// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R007
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-023, C-059, C-063, C-088
// Constitutional basis: C-059, C-063, C-101

import { longDate, rupees } from '@/lib/api/billing-format';
import type { BillingDocument } from '@/lib/api/billing-types';
import { fillPage, pageCopy } from '@/lib/page-i18n';
import styles from './billing.module.css';

/** The customer's GST tax invoices and credit notes (a refund or credit shows here as a credit note), each opened in the browser, where it can be printed or saved as a PDF. */
export function InvoiceList({
  documents,
  available,
  locale,
}: { documents: BillingDocument[]; available: boolean; locale?: string }) {
  const text = pageCopy(locale);
  if (!available) return <output>{text.billingInvoicesUnavailable}</output>;
  if (documents.length === 0) return <p>{text.billingInvoicesNone}</p>;
  const numbers = new Map(documents.map((item) => [item.documentId, item.documentNumber]));
  return (
    <table className={styles.table}>
      <caption className="visually-hidden">{text.billingInvoicesCaption}</caption>
      <thead>
        <tr>
          <th scope="col">{text.billingColDate}</th>
          <th scope="col">{text.billingColDocument}</th>
          <th scope="col">{text.billingColNumber}</th>
          <th scope="col">{text.billingColAmount}</th>
          <th scope="col">{text.billingColOpen}</th>
        </tr>
      </thead>
      <tbody>
        {documents.map((item) => (
          <tr key={item.documentId}>
            <td>{longDate(item.issuedAt)}</td>
            <td>
              {item.documentKind === 'CREDIT_NOTE' ? text.billingCreditNote : text.billingTaxInvoice}
              {item.originalDocumentId && numbers.has(item.originalDocumentId) ? (
                <span className={styles.muted}>
                  {' '}
                  {fillPage(text.billingAgainst, { number: numbers.get(item.originalDocumentId) ?? '' })}
                </span>
              ) : null}
            </td>
            <td>{item.documentNumber}</td>
            <td>
              {item.documentKind === 'CREDIT_NOTE'
                ? fillPage(text.billingCredit, { amount: rupees(item.totalPaise) })
                : rupees(item.totalPaise)}
            </td>
            <td>
              <a
                href={`/api/billing/documents/${encodeURIComponent(item.documentId)}`}
                rel="noreferrer"
                target="_blank"
              >
                {fillPage(text.billingOpenNumber, { number: item.documentNumber })}
              </a>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
