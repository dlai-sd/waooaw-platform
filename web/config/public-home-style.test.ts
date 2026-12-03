// Implements: architecture/reference/ux/public-home-theme-amendment.md (A1 to A13); work-contracts/WC-193-public-home-page-midnight-template.md WC193-R001, R003, R007
// Constitutional basis: C-002 (Evidence Integrity), C-059 (Implementation Traceability)
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { formatPublicOffer, publicOfferConfig } from './public-offer';
import { listPublicProfessionals } from './professionals';
import { themeConfig } from './theme';

const css = readFileSync(path.join(process.cwd(), 'app/(public)/public-home.css'), 'utf8');
const globals = readFileSync(path.join(process.cwd(), 'app/globals.css'), 'utf8');
const declarations = css.split('\n').filter((line) => /^\s+[a-z-]+:/.test(line));

describe('public home stylesheet follows the amended UX standard', () => {
  it('contains no hardcoded colour: every colour comes from a token', () => {
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
    expect(css).not.toMatch(/\b(?:rgb|rgba|hsl|hsla)\(/);
  });

  it('sizes type in steps, never with the viewport, and keeps letter spacing at zero', () => {
    expect(css).not.toMatch(/clamp\(|\d(?:vw|vmin|vmax)\b/);
    expect(css).not.toMatch(/letter-spacing:(?!\s*0;)/);
    const sizes = declarations.filter((line) => /^\s+font-size:/.test(line));
    expect(sizes.length).toBeGreaterThan(10);
    for (const line of sizes) {
      const rem = /([\d.]+)rem/.exec(line);
      const px = /([\d.]+)px/.exec(line);
      if (rem) expect(Number(rem[1]) * 16).toBeGreaterThanOrEqual(12);
      if (px) expect(Number(px[1])).toBeGreaterThanOrEqual(12);
    }
  });

  it('uses logical properties only, so right-to-left layouts mirror', () => {
    const physical =
      /^\s+(?:margin|padding)-(?:left|right|top|bottom):|^\s+(?:left|right|top|bottom):|^\s+border-(?:left|right|top|bottom)(?:-[a-z]+)?:|^\s+text-align:\s*(?:left|right)|^\s+float:|^\s+(?:width|height|min-width|min-height|max-width|max-height):/;
    expect(declarations.filter((line) => physical.test(line))).toEqual([]);
  });

  it('keeps commands, tabs and toggles at least 44px tall', () => {
    for (const selector of ['.pm-btn', '.pm-tab', '.pm-segment button', '.pm-toggles span', '.pm-footer a']) {
      const block = css
        .replace(/\/\*[\s\S]*?\*\//g, '')
        .split('}')
        .find((part) =>
          part
            .split('{')[0]
            .split(',')
            .some((name) => name.trim() === selector)
        );
      expect(block).toMatch(/min-block-size:\s*44px/);
    }
  });

  it('stops every animation for visitors who ask for reduced motion and never uses a second frosted layer', () => {
    const reduced = css.slice(css.indexOf('@media (prefers-reduced-motion: reduce)'));
    expect(reduced).toMatch(/\.pm-captions-track[^}]*animation:\s*none/);
    expect(css.match(/^\s+backdrop-filter:/gm)).toHaveLength(1);
  });

  it('uses the CTA colour only on acquisition commands and the sector colours only to identify a profession', () => {
    const ctaUses = css.split('\n').filter((line) => line.includes('--color-cta'));
    expect(ctaUses.length).toBeGreaterThan(0);
    const blocks = css.split('}');
    for (const block of blocks.filter((value) => value.includes('--color-cta')))
      expect(block).toMatch(/\.pm-btn-cta|\.pm-shell \.pm-btn-cta/);
    expect(css).not.toMatch(/--color-brand-orange/);
    expect(css).not.toMatch(/--color-pending/);
  });
});

describe('public home tokens', () => {
  it('defines the CTA and sector colours in both themes, with each sector distinct', () => {
    for (const name of [
      '--color-cta',
      '--color-sector-marketing',
      '--color-sector-farming',
      '--color-sector-learning',
      '--color-sector-markets',
    ])
      expect(globals.match(new RegExp(`${name}:`, 'g'))).toHaveLength(2);
    const midnight = Object.values(themeConfig.sector).map((value) => value.midnight);
    expect(new Set(midnight).size).toBe(4);
    for (const value of [themeConfig.cta.midnight, themeConfig.cta.light, ...midnight])
      expect(globals.toLowerCase()).toContain(value.toLowerCase());
    expect<string>(themeConfig.cta.midnight).not.toBe(themeConfig.brandOrange);
  });
});

describe('public offer and availability', () => {
  it('shows the teaser as a starting amount with GST included, from typed configuration', () => {
    expect(formatPublicOffer()).toEqual({ amount: 'From ₹2,000', detail: '/month · GST included' });
    expect(formatPublicOffer({ ...publicOfferConfig, gstIncluded: false }).detail).toBe('/month');
  });

  it('marks only Digital Marketing as available today', () => {
    const available = listPublicProfessionals()
      .filter(({ availability }) => availability === 'available')
      .map(({ slug }) => slug);
    expect(available).toEqual([publicOfferConfig.professionalSlug]);
    expect(listPublicProfessionals().filter(({ availability }) => availability === 'joining-soon')).toHaveLength(3);
  });
});
