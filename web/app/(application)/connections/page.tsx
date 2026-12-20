// Implements: work-contracts/WC-149-paid-provider-consumption-and-customer-account-connection.md WC149-R008, WC149-R010
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-026, C-059, C-063
// Constitutional basis: C-059, C-063, C-101

import { ConnectionsWorkspace } from '@/components/connections/ConnectionsWorkspace';
import { SocialAccountsSection } from '@/components/connections/SocialAccountsSection';
import { getRequestI18n } from '@/lib/i18n-server';
import { pageCopy } from '@/lib/page-i18n';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { noticeFromParams } from '@/lib/provider-connections-client';
import { getServerAccessToken } from '@/lib/server-auth';

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

// The return address carries only fixed codes; anything else is ignored so no query text is ever rendered.
export default async function ConnectionsPage({ searchParams }: { searchParams: SearchParams }) {
  const accessToken = await getServerAccessToken();
  const staff = accessToken ? (await resolvePlatformAccess(accessToken)).administrator : false;
  const text = pageCopy((await getRequestI18n()).locale);
  return (
    <section aria-labelledby="connections-title" className="portal-page providers-admin connections-page">
      <header className="portal-heading">
        <p className="eyebrow">{text.connectionsEyebrow}</p>
        <h1 id="connections-title">{text.connectionsTitle}</h1>
        <p>{text.connectionsIntro}</p>
      </header>
      <ConnectionsWorkspace initialNotice={noticeFromParams(await searchParams)} staff={staff} />
      <SocialAccountsSection skip={['facebook']} staff={staff} />
    </section>
  );
}
