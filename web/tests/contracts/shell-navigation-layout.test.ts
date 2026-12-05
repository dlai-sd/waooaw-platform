/** @jest-environment node */

import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const css = readFileSync(join(process.cwd(), 'app/globals.css'), 'utf8');

function declarationsOf(selector: string): string {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) throw new Error(`Missing rule: ${selector}`);
  return css.slice(start, css.indexOf('}', start));
}

describe('protected shell navigation never covers the page', () => {
  const navigationWidth = /\.side-navigation\[data-expanded="true"\]\s*\{\s*width:\s*(\d+)px;/.exec(css)?.[1];
  const expandedShell =
    '.app-shell-customer:has(.side-navigation[data-expanded="true"]),\n.app-shell-founder:has(.side-navigation[data-expanded="true"])';

  it('reserves the expanded navigation width for the page column', () => {
    expect(navigationWidth).toBeDefined();
    expect(declarationsOf(expandedShell)).toContain(`--nav-width: ${navigationWidth}px;`);
    expect(css).toMatch(
      /\.app-shell-customer,\s*\.app-shell-founder\s*\{[^}]*grid-template-columns:\s*var\(--nav-width\) minmax\(0, 1fr\);/
    );
  });

  it('keeps the page column full width while the navigation is hidden, which is its default', () => {
    expect(declarationsOf('.app-shell-customer,\n.app-shell-founder')).toContain('--nav-width: 0px;');
    expect(css).toMatch(/\.side-navigation:not\(\[data-expanded="true"\]\)\s*\{\s*display:\s*none/);
    expect(declarationsOf('.side-navigation')).toContain('width: 76px;');
  });

  it('keeps the small-screen overlay from pushing the page', () => {
    const mobile = css.slice(css.indexOf('@media (max-width: 899px)'));
    expect(mobile).toMatch(
      /\.app-shell-customer:has\(\.side-navigation\[data-expanded="true"\]\),\s*\.app-shell-founder:has\(\.side-navigation\[data-expanded="true"\]\)\s*\{\s*--nav-width:\s*0px;/
    );
  });
});
