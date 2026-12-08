/** @jest-environment node */

// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R001, WC200-R002, WC200-R005, WC200-R006
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R001, WC201-R005
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { contrastRatio, paletteStyle, paletteTones, toneSurfaces } from '@/lib/skin';
import { hasColourLiteral, leafBlocks, readCss, topLevelParts, type Block } from './css-blocks';

const source = readCss('app/skins.css');
const blocks = leafBlocks(source);
const declaresSkinToken = (block: Block) => /(^|;|\s)--skin-[a-z0-9-]+\s*:/.test(block.body);

function tokensFor(skin: string, theme: string): Record<string, string> {
  const selector = `:root[data-theme="${theme}"] .app-shell[data-skin="${skin}"]`;
  const block = blocks.find((candidate) => candidate.selector === selector && candidate.body.includes('--skin-bg'));
  if (!block) throw new Error(`Missing token block: ${selector}`);
  const tokens: Record<string, string> = {};
  for (const match of block.body.matchAll(/--skin-([a-z0-9-]+)\s*:\s*([^;]+);/g)) tokens[match[1]] = match[2].trim();
  return tokens;
}

const skins = ['classic', 'pulse', 'sunrise'];
const themes = ['light', 'dark'] as const;
const required = ['bg', 'panel', 'panel-2', 'line', 'ink', 'muted', 'accent', 'on-accent', 'accent-ink', 'wash'];

describe('every skin is complete in light and dark (WC200-R001)', () => {
  it.each(skins.flatMap((skin) => themes.map((theme) => [skin, theme] as const)))('%s %s', (skin, theme) => {
    const tokens = tokensFor(skin, theme);
    for (const name of required) expect(tokens[name]).toBeDefined();
  });
});

describe('skins stay readable (WC200-R005)', () => {
  it.each(skins.flatMap((skin) => themes.map((theme) => [skin, theme] as const)))(
    '%s %s keeps text, accent and button text at 4.5:1',
    (skin, theme) => {
      const t = tokensFor(skin, theme);
      expect(contrastRatio(t.ink, t.bg)).toBeGreaterThanOrEqual(4.5);
      expect(contrastRatio(t.ink, t.panel)).toBeGreaterThanOrEqual(4.5);
      expect(contrastRatio(t.muted, t.bg)).toBeGreaterThanOrEqual(4.5);
      expect(contrastRatio(t.muted, t.panel)).toBeGreaterThanOrEqual(4.5);
      expect(contrastRatio(t['on-accent'], t.accent)).toBeGreaterThanOrEqual(4.5);
      expect(contrastRatio(t['accent-ink'], t.panel)).toBeGreaterThanOrEqual(4.5);
      expect(contrastRatio(t['accent-ink'], t.bg)).toBeGreaterThanOrEqual(4.5);
    }
  );

  it.each(skins.flatMap((skin) => themes.map((theme) => [skin, theme] as const)))(
    '%s %s text stays readable on every palette surface tone',
    (skin, theme) => {
      const t = tokensFor(skin, theme);
      for (const tone of paletteTones) {
        const surfaces = toneSurfaces[theme][tone];
        for (const surface of [surfaces.bg, surfaces.panel, surfaces.panel2]) {
          expect(contrastRatio(t.ink, surface)).toBeGreaterThanOrEqual(4.5);
          expect(contrastRatio(t.muted, surface)).toBeGreaterThanOrEqual(4.5);
        }
      }
    }
  );
});

describe('skins are token values only (WC200-R002)', () => {
  it('writes colour literals only inside token blocks', () => {
    const offenders = blocks
      .filter((block) => !declaresSkinToken(block))
      .filter((block) => hasColourLiteral(block.body))
      .map((block) => block.selector);
    expect(offenders).toEqual([]);
  });

  it('never declares a status, boundary, brand or override token', () => {
    const forbidden = /(^|;|\s)--(blue|green|orange|stop|color-error|color-override|color-brand-[a-z]+)\s*:/;
    expect(blocks.filter((block) => forbidden.test(block.body)).map((block) => block.selector)).toEqual([]);
  });

  it('keeps every rule inside a skinned signed-in shell or its own appearance controls', () => {
    const outside = blocks
      .map((block) => block.selector)
      .filter((selector) => !/^(0%|100%)$/.test(selector))
      .filter(
        (selector) =>
          !topLevelParts(selector).every((part) =>
            /\.app-shell\[data-skin|^\.skin-(studio|swatch|custom|row)\b/.test(part)
          )
      );
    expect(outside).toEqual([]);
    // The data-skin attribute is the one mark. No shell is named, so no public or sign-in page can be reached.
    expect(source).not.toMatch(/\.app-shell-(customer|public|auth|founder)/);
  });
});

describe('skin motion (WC200-R006)', () => {
  it('uses only the standard durations and the one ambient pulse', () => {
    const durations = new Set(
      [...source.matchAll(/(\d+(?:\.\d+)?)(ms|s)\b/g)].map((match) => `${match[1]}${match[2]}`)
    );
    for (const duration of durations) expect(['150ms', '250ms', '400ms', '2400ms', '0.01ms']).toContain(duration);
    expect(durations.has('2400ms')).toBe(true);
  });

  it('pulses only where a page marks real work as live', () => {
    const animated = blocks.filter((block) => /animation\s*:\s*var\(--skin-pulse\)/.test(block.body));
    expect(animated.map((block) => block.selector)).toEqual(['.app-shell[data-skin] [data-live="true"]::before']);
  });

  it('turns all skin motion off for the system and the saved reduce-motion settings', () => {
    expect(source).toMatch(/@media \(prefers-reduced-motion: reduce\)/);
    expect(source).toMatch(/\[data-reduce-motion="true"\]/);
    expect(source).toMatch(/\[data-motion-choice="reduce"\]/);
  });

  it('uses the same pulse animation in the stylesheet and in the palette code', () => {
    const pulseBlock = blocks.find((block) => block.selector === '.app-shell[data-skin="pulse"]');
    const fromCss = /--skin-pulse:\s*([^;]+);/.exec(pulseBlock?.body ?? '')?.[1];
    expect(fromCss).toBe(paletteStyle({ pulse: 'on' }, 'dark')['--skin-pulse']);
    expect(source).toMatch(/@keyframes skin-pulse/);
  });
});
