/** @jest-environment node */

// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R001, WC200-R002, WC200-R005, WC200-R006
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { contrastRatio, paletteStyle, paletteTones, toneSurfaces } from '@/lib/skin';

const source = readFileSync(join(process.cwd(), 'app/skins.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');

type Block = { selector: string; body: string };

// Leaf rules only: a block with no nested block. @media and @keyframes wrappers are skipped, their rules are kept.
function leafBlocks(css: string): Block[] {
  const blocks: Block[] = [];
  let depth = 0;
  let selectorStart = 0;
  const stack: number[] = [];
  for (let index = 0; index < css.length; index += 1) {
    const char = css[index];
    if (char === '{') {
      stack.push(index);
      depth += 1;
      selectorStart = index + 1;
    } else if (char === '}') {
      const open = stack.pop() ?? 0;
      depth -= 1;
      const inner = css.slice(open + 1, index);
      if (!inner.includes('{')) {
        const before = css.slice(0, open);
        const selector = before.slice(Math.max(before.lastIndexOf('}'), before.lastIndexOf('{')) + 1).trim();
        blocks.push({ selector, body: inner });
      }
      selectorStart = index + 1;
    }
  }
  expect(depth).toBe(0);
  expect(selectorStart).toBeGreaterThan(0);
  return blocks;
}

const blocks = leafBlocks(source);

// Splits a selector list at commas that are not inside :is(...) or other parentheses.
function topLevelParts(selector: string): string[] {
  const parts: string[] = [];
  let level = 0;
  let current = '';
  for (const char of selector) {
    if (char === '(') level += 1;
    if (char === ')') level -= 1;
    if (char === ',' && level === 0) {
      parts.push(current.trim());
      current = '';
    } else current += char;
  }
  parts.push(current.trim());
  return parts;
}
const declaresSkinToken = (block: Block) => /(^|;|\s)--skin-[a-z0-9-]+\s*:/.test(block.body);

function tokensFor(skin: string, theme: string): Record<string, string> {
  const selector = `:root[data-theme="${theme}"] .app-shell-customer[data-skin="${skin}"]`;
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
      .filter((block) => /#[0-9a-f]{3,8}\b|rgba?\(|hsla?\(/i.test(block.body))
      .map((block) => block.selector);
    expect(offenders).toEqual([]);
  });

  it('never declares a status, boundary, brand or override token', () => {
    const forbidden = /(^|;|\s)--(blue|green|orange|stop|color-error|color-override|color-brand-[a-z]+)\s*:/;
    expect(blocks.filter((block) => forbidden.test(block.body)).map((block) => block.selector)).toEqual([]);
  });

  it('keeps every rule inside the customer shell or its own appearance controls', () => {
    const outside = blocks
      .map((block) => block.selector)
      .filter((selector) => !/^(0%|100%)$/.test(selector))
      .filter(
        (selector) =>
          !topLevelParts(selector).every((part) =>
            /\.app-shell-customer|^\.skin-(quick|studio|swatch|custom|row)\b/.test(part)
          )
      );
    expect(outside).toEqual([]);
    expect(source).not.toMatch(/\.app-shell-(public|auth|founder)/);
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
    expect(animated.map((block) => block.selector)).toEqual([
      '.app-shell-customer[data-skin] [data-live="true"]::before',
    ]);
  });

  it('turns all skin motion off for the system and the saved reduce-motion settings', () => {
    expect(source).toMatch(/@media \(prefers-reduced-motion: reduce\)/);
    expect(source).toMatch(/\[data-reduce-motion="true"\]/);
  });

  it('uses the same pulse animation in the stylesheet and in the palette code', () => {
    const pulseBlock = blocks.find((block) => block.selector === '.app-shell-customer[data-skin="pulse"]');
    const fromCss = /--skin-pulse:\s*([^;]+);/.exec(pulseBlock?.body ?? '')?.[1];
    expect(fromCss).toBe(paletteStyle({ pulse: 'on' }, 'dark')['--skin-pulse']);
    expect(source).toMatch(/@keyframes skin-pulse/);
  });
});
