// Implements: work-contracts/WC-078-public-acquisition-experience-plan.md §Search Discovery Contract
// Implements: work-contracts/WC-194-public-page-polish-signout-home-and-search-basics.md WC194-R006, R007, R008
// Constitutional basis: C-002 (Evidence Integrity), C-059 (Implementation Traceability)
import type { Metadata } from 'next';
import { getPublicProfessional } from '@/config/professionals';
import { publicOfferConfig } from '@/config/public-offer';
import { absoluteUrl, siteConfig } from '@/config/site';

export const shareImage = {
  url: absoluteUrl('/og/waooaw-share.jpg'),
  width: 1200,
  height: 630,
  alt: 'WAOOAW: Hire. Tune. Work. Trust.',
};

export const homeTitle = 'WAOOAW | Hire expert AI professionals for your business';
export const homeDescription =
  'WAOOAW is where businesses employ expert AI professionals. Chat on WhatsApp, steer on the web, and keep every action inside written rules.';

export function publicMetadata(
  title: string,
  description: string,
  path: string,
  type: 'website' | 'article' = 'website'
): Metadata {
  const canonical = absoluteUrl(path);
  const production = siteConfig.environment === 'production';
  return {
    title,
    description,
    robots: { index: production, follow: production },
    // No hreflang: every language shows the same English page today, and a language tag would claim otherwise.
    alternates: { canonical },
    openGraph: { type, title, description, url: canonical, siteName: siteConfig.name, images: [shareImage] },
    twitter: { card: 'summary_large_image', title, description, images: [shareImage.url] },
  };
}

// Site-verification tags for Google Search Console and Bing Webmaster Tools. They are emitted only when set.
export function verificationMetadata(
  env: Record<string, string | undefined> = process.env
): Metadata['verification'] | undefined {
  const clean = (value: string | undefined) =>
    value && /^[A-Za-z0-9_-]{8,128}$/.test(value.trim()) ? value.trim() : undefined;
  const google = clean(env.GOOGLE_SITE_VERIFICATION);
  const bing = clean(env.BING_SITE_VERIFICATION);
  if (!google && !bing) return undefined;
  return { ...(google ? { google } : {}), ...(bing ? { other: { 'msvalidate.01': bing } } : {}) };
}

// The published price of the one available professional, from the same typed config the page shows.
export function homeOfferData() {
  const professional = getPublicProfessional(publicOfferConfig.professionalSlug);
  if (!professional) return null;
  const url = absoluteUrl(`/professionals/${professional.slug}`);
  return {
    '@context': 'https://schema.org',
    '@type': 'Service',
    name: professional.name,
    description: professional.summary,
    serviceType: professional.domain,
    url,
    areaServed: 'IN',
    provider: { '@type': 'Organization', name: siteConfig.name, url: absoluteUrl('/') },
    offers: {
      '@type': 'Offer',
      url,
      priceCurrency: 'INR',
      priceSpecification: {
        '@type': 'PriceSpecification',
        minPrice: publicOfferConfig.fromAmountInr,
        priceCurrency: 'INR',
        valueAddedTaxIncluded: publicOfferConfig.gstIncluded,
        unitText: publicOfferConfig.period,
      },
    },
  };
}

export function breadcrumbData(name: string, path: string) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Home', item: absoluteUrl('/') },
      { '@type': 'ListItem', position: 2, name, item: absoluteUrl(path) },
    ],
  };
}
