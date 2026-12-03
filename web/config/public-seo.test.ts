// Implements: work-contracts/WC-194-public-page-polish-signout-home-and-search-basics.md WC194-R004, R005, R006, R007, R008
// Constitutional basis: C-002 (Evidence Integrity), C-059 (Implementation Traceability)
import { readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import manifest from '@/app/manifest';
import { siteConfig } from './site';
import {
  homeDescription,
  homeOfferData,
  homeTitle,
  publicMetadata,
  shareImage,
  verificationMetadata,
} from '@/lib/public-seo';

const pub = (...parts: string[]) => path.join(process.cwd(), 'public', ...parts);

function png(file: string) {
  const bytes = readFileSync(pub(file));
  return { width: bytes.readUInt32BE(16), height: bytes.readUInt32BE(20), colourType: bytes[25] };
}

describe('tab icons', () => {
  it('are transparent PNGs of the approved logo at the sizes the page declares', () => {
    for (const [file, size] of [
      ['icons/icon-32.png', 32],
      ['icons/icon-192.png', 192],
      ['icons/icon-512.png', 512],
      ['icons/apple-touch-icon.png', 180],
      ['icons/icon-maskable-512.png', 512],
    ] as const) {
      const { width, height, colourType } = png(file);
      expect([width, height]).toEqual([size, size]);
      // Colour type 6 is RGBA: the three transparent icons keep an alpha channel.
      if (!file.includes('apple') && !file.includes('maskable')) expect(colourType).toBe(6);
    }
  });

  it('are the only icons the manifest names, and the old icon route is gone', () => {
    const sources = (manifest().icons ?? []).map(({ src }) => src);
    expect(sources).toEqual(['/icons/icon-192.png', '/icons/icon-512.png', '/icons/icon-maskable-512.png']);
    for (const source of sources) expect(statSync(pub(source.slice(1))).size).toBeGreaterThan(0);
    expect(() => statSync(path.join(process.cwd(), 'app/icon.tsx'))).toThrow();
  });
});

describe('search and share metadata', () => {
  it('describes the current positioning in a title and description that fit a results page', () => {
    expect(homeTitle.length).toBeLessThanOrEqual(60);
    expect(homeDescription.length).toBeLessThanOrEqual(160);
    expect(`${homeTitle} ${homeDescription}`).not.toMatch(/\b\d+\s?(%|minutes?|days?)\b|guarantee|free trial/i);
  });

  it('uses a 1200x630 share card under 150KB for Open Graph and Twitter, and emits no hreflang', () => {
    const file = shareImage.url.replace(siteConfig.canonicalOrigin, '');
    expect([shareImage.width, shareImage.height]).toEqual([1200, 630]);
    expect(statSync(pub(file.slice(1))).size).toBeLessThan(150 * 1024);
    const metadata = publicMetadata('T', 'D', '/blogs');
    expect(metadata.openGraph?.images).toEqual([shareImage]);
    expect(metadata.twitter?.images).toEqual([shareImage.url]);
    expect(metadata.alternates).toEqual({ canonical: `${siteConfig.canonicalOrigin}/blogs` });
  });

  it('adds Google and Bing verification only when a well-formed code is set', () => {
    expect(verificationMetadata({})).toBeUndefined();
    expect(
      verificationMetadata({ GOOGLE_SITE_VERIFICATION: '  ', BING_SITE_VERIFICATION: 'bad value<script>' })
    ).toBeUndefined();
    expect(verificationMetadata({ GOOGLE_SITE_VERIFICATION: 'abcDEF123_-xyz' })).toEqual({ google: 'abcDEF123_-xyz' });
    expect(
      verificationMetadata({ GOOGLE_SITE_VERIFICATION: 'abcDEF123_-xyz', BING_SITE_VERIFICATION: 'BING0123456789' })
    ).toEqual({
      google: 'abcDEF123_-xyz',
      other: { 'msvalidate.01': 'BING0123456789' },
    });
  });
});

describe('home structured data', () => {
  it('states the published price from the typed offer and claims no rating, review or count', () => {
    const data = homeOfferData() as Record<string, unknown>;
    expect(data['@type']).toBe('Service');
    expect(data.offers).toMatchObject({
      '@type': 'Offer',
      priceCurrency: 'INR',
      priceSpecification: { minPrice: 2000, priceCurrency: 'INR', valueAddedTaxIncluded: true, unitText: 'month' },
    });
    expect(JSON.stringify(data)).not.toMatch(/aggregateRating|review|ratingValue|ratingCount/i);
  });
});
