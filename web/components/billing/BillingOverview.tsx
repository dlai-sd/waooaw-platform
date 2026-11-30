// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R007
// Constitutional basis: C-023, C-049, C-059, C-088

import Link from 'next/link';
import type { BillingOverview as Overview } from '@/lib/api/billing-types';
import { HireBillingCard } from './HireBillingCard';
import { InvoiceList } from './InvoiceList';
import styles from './billing.module.css';

/** The customer's Billing page: every hired agent's plan and renewal, then every GST invoice and credit note. */
export function BillingOverview({ overview }: { overview: Overview }) {
  return (
    <div className={styles.stack}>
      {overview.hires.length === 0 ? (
        <p>
          You have not hired an agent yet. When you do, its plan, renewals and invoices appear here.{' '}
          <Link href="/marketplace">See the agents you can hire</Link>
        </p>
      ) : (
        overview.hires.map((hire) => <HireBillingCard hire={hire} key={hire.relationshipId} />)
      )}
      <section aria-labelledby="invoices-title">
        <h2 id="invoices-title">Invoices and credit notes</h2>
        <InvoiceList available={overview.documentsAvailable} documents={overview.documents} />
      </section>
    </div>
  );
}
