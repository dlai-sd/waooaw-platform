// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R002, R003, R006, R011, R012
// Constitutional basis: C-042 (Plain Business Wording), C-059 (Implementation Traceability)
import { readFileSync } from 'node:fs';
import path from 'node:path';

const css = readFileSync(path.join(process.cwd(), 'app/globals.css'), 'utf8');

const block = (selector: string) => {
  const start = css.split('\n').findIndex((line) => line.trim() === `${selector} {`);
  expect(start).toBeGreaterThanOrEqual(0);
  const lines = css.split('\n').slice(start);
  return lines
    .slice(
      0,
      lines.findIndex((line) => line.trim() === '}')
    )
    .join('\n');
};

const luminance = (hex: string) => {
  const [r, g, b] = [1, 3, 5]
    .map((index) => Number.parseInt(hex.slice(index, index + 2), 16) / 255)
    .map((value) => (value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a: string, b: string) => {
  const [high, low] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (high + 0.05) / (low + 0.05);
};
const token = (scope: string, name: string) => {
  const from = css.indexOf(scope);
  const found = new RegExp(`${name}:\\s*(#[0-9a-fA-F]{6})`).exec(css.slice(from));
  expect(found).not.toBeNull();
  return (found as RegExpExecArray)[1];
};

describe('WC-197 portal styles', () => {
  it('shows the signed-in logo at 60px in a 72px bar', () => {
    expect(block('.app-topbar .brand-link img')).toMatch(/block-size:\s*60px/);
    expect(css).toMatch(/--topbar-height:\s*72px/);
  });

  it('hides the navigation until it is asked for', () => {
    expect(css).toMatch(/\.side-navigation:not\(\[data-expanded="true"\]\)\s*\{\s*display:\s*none/);
  });

  it('keeps the lighter selected ring at 3:1 or better in both themes', () => {
    const lightRing = token(':root', '--color-focus-soft');
    const darkRing = token(':root[data-theme="dark"]', '--color-focus-soft');
    expect(contrast(lightRing, token(':root', '--color-surface'))).toBeGreaterThanOrEqual(3);
    expect(contrast(lightRing, token(':root', '--color-surface-subtle'))).toBeGreaterThanOrEqual(3);
    expect(contrast(darkRing, token(':root[data-theme="dark"]', '--color-surface'))).toBeGreaterThanOrEqual(3);
    expect(contrast(darkRing, token(':root[data-theme="dark"]', '--color-surface-subtle'))).toBeGreaterThanOrEqual(3);
    expect(css).toMatch(/\.portal-guide textarea:focus-visible\s*\{\s*outline:\s*2px solid var\(--color-focus-soft\)/);
  });

  it('draws conversation messages and suggested actions without borders', () => {
    for (const selector of ['.conversation-message', '.conversation-card', '.guide-message'])
      expect(block(selector)).toMatch(/border:\s*0/);
    expect(css).not.toMatch(/\.message-meta/);
    expect(css).not.toMatch(/\.conversation-separator::(?:before|after)/);
  });
});
