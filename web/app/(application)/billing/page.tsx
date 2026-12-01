// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R007
// Constitutional basis: C-023, C-049, C-059, C-088

import { redirect } from 'next/navigation';
import { BillingOverview } from '@/components/billing/BillingOverview';
import { StateView } from '@/components/system/StateView';
import { getBillingOverview } from '@/lib/api/billing';
import { getServerAccessToken } from '@/lib/server-auth';

export default async function BillingPage() {
  const accessToken = await getServerAccessToken();
  if (!accessToken) redirect('/login');
  const result = await getBillingOverview(accessToken);
  if (result.kind === 'registration-required')
    return (
      <StateView
        actionHref="/register?returnTo=%2Fbilling"
        actionLabel="Finish registration"
        kind="empty"
        title="Finish registration to see billing"
        description="Billing is shown once your registration is complete. Nothing has been charged."
      />
    );
  if (result.kind === 'unavailable')
    return (
      <StateView
        actionHref="/billing"
        actionLabel="Try again"
        kind="error"
        title="Billing is not available right now"
        description="We could not reach billing, so your plan and invoices are not shown. Nothing has been charged or changed. Please try again in a moment."
      />
    );
  return (
    <section aria-labelledby="billing-title" className="portal-page">
      <header className="portal-heading">
        <p className="eyebrow">Plan and invoices</p>
        <h1 id="billing-title">Billing</h1>
        <p>
          Your plan and price (GST included), when it renews, what you have used, and a GST tax invoice for every
          payment.
        </p>
      </header>
      <BillingOverview overview={result.overview} />
    </section>
  );
}
