/** @jest-environment node */
// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R006

import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const css = readFileSync(join(process.cwd(), 'app/globals.css'), 'utf8');

function ruleOf(selector: string): string {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) throw new Error(`Missing rule: ${selector}`);
  return css.slice(start, css.indexOf('}', start));
}

describe('the workspace layout follows the width of the workspace', () => {
  it('makes the workspace a size container', () => {
    expect(css).toMatch(/\.op-shell\s*\{\s*container-type:\s*inline-size;/);
  });

  it('drops to two columns, with the dock below, when the workspace is narrower than 64rem, whatever the window', () => {
    const block = /@container \(max-width: 63\.99rem\) \{([\s\S]*?)\n\}/.exec(css)?.[1] ?? '';
    expect(block).toMatch(/\.op-body\s*\{\s*grid-template-columns:\s*minmax\(0, 14rem\) minmax\(0, 1fr\);/);
    expect(block).toMatch(/\.op-dock\s*\{\s*grid-column:\s*1 \/ -1;\s*position:\s*static;/);
  });

  it('drops to one column when the workspace is narrower than 40rem', () => {
    expect(css).toMatch(
      /@container \(max-width: 40rem\) \{\s*\.op-body\s*\{\s*grid-template-columns:\s*minmax\(0, 1fr\);/
    );
  });
});

describe('Emergency Stop is a small quiet control', () => {
  it('is not a large filled red button', () => {
    const rule = ruleOf('.stop-control button');
    expect(rule).toContain('min-height: 32px;');
    expect(rule).not.toMatch(/background:\s*var\(--stop\)/);
    expect(rule).not.toContain('min-height: 56px');
  });

  it('turns red only when it is used or about to be', () => {
    expect(css).toMatch(
      /\.stop-control\[data-state="confirmed"\] button,\s*\.stop-control\[data-state="failed"\] button\s*\{[^}]*color:\s*var\(--stop\)/
    );
  });
});

describe('the stylesheet stays well formed', () => {
  it('has as many closing braces as opening ones', () => {
    const stripped = css.replace(/\/\*[\s\S]*?\*\//g, '');
    expect(stripped.split('{').length).toBe(stripped.split('}').length);
  });
});
