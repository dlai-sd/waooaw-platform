/** @jest-environment node */

// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R004, WC201-R006, WC201-R007
// Implements: architecture/reference/ux/customer-portal-layout-amendment.md L3, L4, L5
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { hasColourLiteral, leafBlocks, readCss, topLevelParts } from './css-blocks';

const source = readCss('app/layout-parts.css');
const blocks = leafBlocks(source);
const bodyOf = (selector: string) => blocks.filter((block) => block.selector === selector).map((block) => block.body);

describe('layout parts read tokens only', () => {
  it('writes no colour literal', () => {
    expect(blocks.filter((block) => hasColourLiteral(block.body)).map((block) => block.selector)).toEqual([]);
  });

  it('never declares a status, boundary, brand or override token', () => {
    const forbidden = /(^|;|\s)--(blue|green|orange|stop|color-error|color-override|color-brand-[a-z]+)\s*:/;
    expect(blocks.filter((block) => forbidden.test(block.body)).map((block) => block.selector)).toEqual([]);
  });

  it('uses only the standard durations', () => {
    const durations = new Set(
      [...source.matchAll(/(\d+(?:\.\d+)?)(ms|s)\b/g)].map((match) => `${match[1]}${match[2]}`)
    );
    for (const duration of durations) expect(['150ms', '400ms']).toContain(duration);
  });
});

describe('completeness never uses evidence green or red (L4)', () => {
  it('maps done to the accent, waiting to pending orange and to do to the muted tone', () => {
    const tokens = blocks.find((block) => block.selector === '.completeness')?.body ?? '';
    expect(tokens).toMatch(/--completeness-done:\s*var\(--skin-accent-ink, var\(--color-command-blue\)\)/);
    expect(tokens).toMatch(/--completeness-waiting:\s*var\(--orange\)/);
    expect(tokens).toMatch(/--completeness-todo:\s*var\(--muted\)/);
  });

  it('names no green or error colour anywhere in the file', () => {
    expect(source).not.toMatch(/var\(--(green|color-error|color-override|stop|orbit-green)\)/);
  });
});

describe('density is a personal choice that never shrinks a touch target (L3)', () => {
  it('applies compact rules only for fine pointers', () => {
    const compact = source.indexOf('data-density="compact"');
    const media = source.indexOf('@media (pointer: fine)');
    expect(media).toBeGreaterThan(-1);
    expect(compact).toBeGreaterThan(media);
    const outside = source.slice(0, media);
    expect(outside).not.toMatch(/data-density="compact"|data-density-hint/);
  });

  it('lets a screen suggest only while the person has not chosen', () => {
    const hint = blocks.filter((block) => /data-density-hint/.test(block.selector));
    expect(hint.length).toBeGreaterThan(0);
    for (const block of hint) {
      for (const part of topLevelParts(block.selector).filter((candidate) => /data-density-hint/.test(candidate))) {
        expect(part).toContain(':not([data-density])');
      }
    }
  });

  it('changes padding only', () => {
    const rules = blocks.filter((block) => /data-density/.test(block.selector));
    expect(rules.length).toBeGreaterThan(0);
    for (const rule of rules) expect(rule.body.replace(/padding-block:\s*[\d.]+rem;/g, '').trim()).toBe('');
  });
});

describe('section tabs never scroll sideways (L5)', () => {
  it('lets the tab row wrap and the panels break long words', () => {
    expect(bodyOf('.section-tabs-list').join(' ')).toMatch(/flex-wrap:\s*wrap/);
    expect(bodyOf('.section-tabs-panels').join(' ')).toMatch(/overflow-wrap:\s*anywhere/);
    expect(source).not.toMatch(/overflow-x:\s*(auto|scroll)/);
  });

  it('keeps the tab target at 44px and a visible focus ring', () => {
    expect(bodyOf('.section-tab').join(' ')).toMatch(/min-block-size:\s*44px/);
    expect(bodyOf('.section-tab:focus-visible').join(' ')).toMatch(/outline:\s*3px solid var\(--color-focus\)/);
  });

  it('collapses the left column on narrow screens', () => {
    expect(source).toMatch(/@media \(max-width: 899px\)/);
  });
});
