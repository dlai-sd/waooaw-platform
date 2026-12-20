// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R007
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-023, C-049, C-059, C-088
// Constitutional basis: C-059, C-063, C-101

import Link from 'next/link';
import type { BillingOverview as Overview } from '@/lib/api/billing-types';
import { pageCopy } from '@/lib/page-i18n';
import { HireBillingCard } from './HireBillingCard';
import { InvoiceList } from './InvoiceList';
import styles from './billing.module.css';

/** The customer's Billing page: every hired agent's plan and renewal, then every GST invoice and credit note. */
export function BillingOverview({ overview, locale }: { overview: Overview; locale?: string }) {
  const text = pageCopy(locale);
  return (
    <div className={styles.stack}>
      {overview.hires.length === 0 ? (
        <p>
          {text.billingNoHires} <Link href="/marketplace">{text.billingSeeAgents}</Link>
        </p>
      ) : (
        overview.hires.map((hire) => <HireBillingCard hire={hire} key={hire.relationshipId} />)
      )}
      <section aria-labelledby="invoices-title">
        <h2 id="invoices-title">{text.billingInvoicesTitle}</h2>
        <InvoiceList available={overview.documentsAvailable} documents={overview.documents} locale={locale} />
      </section>
    </div>
  );
}
