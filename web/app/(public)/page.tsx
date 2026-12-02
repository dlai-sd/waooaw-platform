// Implements: architecture/reference/ux/public-home-theme-amendment.md (A1 to A11)
// Implements: work-contracts/WC-193-public-home-page-midnight-template.md WC193-R002
// Constitutional basis: C-002 (Evidence Integrity), C-059 (Implementation Traceability)

import { PublicHome } from '@/components/public/home/PublicHome';
import { StructuredData } from '@/components/public/StructuredData';
import { absoluteUrl, siteConfig } from '@/config/site';
import { getRequestI18n } from '@/lib/i18n-server';
import { publicMetadata } from '@/lib/public-seo';

export const metadata = publicMetadata(
  'WAOOAW | Governed digital professionals',
  'Employ a governed digital professional with visible scope, reviewable work, and control that remains yours.',
  '/'
);

export default async function HomePage() {
  const { locale } = await getRequestI18n();
  return (
    <>
      <StructuredData
        value={[
          {
            '@context': 'https://schema.org',
            '@type': 'Organization',
            name: siteConfig.name,
            legalName: siteConfig.company,
            url: absoluteUrl('/'),
            email: siteConfig.contactEmail,
          },
          { '@context': 'https://schema.org', '@type': 'WebSite', name: siteConfig.name, url: absoluteUrl('/') },
        ]}
      />
      <PublicHome locale={locale} />
    </>
  );
}
