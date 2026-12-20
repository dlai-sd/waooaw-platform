// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R007
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-023, C-049, C-059, C-088
// Constitutional basis: C-059, C-063, C-101

import { redirect } from 'next/navigation';
import { BillingOverview } from '@/components/billing/BillingOverview';
import { StateView } from '@/components/system/StateView';
import { getBillingOverview } from '@/lib/api/billing';
import { getRequestI18n } from '@/lib/i18n-server';
import { pageCopy } from '@/lib/page-i18n';
import { getServerAccessToken } from '@/lib/server-auth';

export default async function BillingPage() {
  const accessToken = await getServerAccessToken();
  if (!accessToken) redirect('/login');
  const { locale } = await getRequestI18n();
  const text = pageCopy(locale);
  const result = await getBillingOverview(accessToken);
  if (result.kind === 'registration-required')
    return (
      <StateView
        actionHref="/register?returnTo=%2Fbilling"
        actionLabel={text.billingRegisterAction}
        kind="empty"
        title={text.billingRegisterTitle}
        description={text.billingRegisterBody}
      />
    );
  if (result.kind === 'unavailable')
    return (
      <StateView
        actionHref="/billing"
        actionLabel={text.tryAgain}
        kind="error"
        title={text.billingUnavailableTitle}
        description={text.billingUnavailableBody}
      />
    );
  return (
    <section aria-labelledby="billing-title" className="portal-page">
      <header className="portal-heading">
        <p className="eyebrow">{text.billingEyebrow}</p>
        <h1 id="billing-title">{text.billingTitle}</h1>
        <p>{text.billingIntro}</p>
      </header>
      <BillingOverview locale={locale} overview={result.overview} />
    </section>
  );
}
