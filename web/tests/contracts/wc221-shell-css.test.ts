/** @jest-environment node */

// Implements: work-contracts/WC-221-ai-native-trial-recovery.md S-06, S-07, A-03, A-04
// Constitutional basis: C-059 (Implementation Traceability)

import { leafBlocks, readCss } from './css-blocks';

const globals = leafBlocks(readCss('app/globals.css'));
const parts = leafBlocks(readCss('app/layout-parts.css'));
const founder = leafBlocks(readCss('app/founder-pages.css'));
const flat = (selector: string) => selector.replace(/\s+/g, ' ');
const bodyOf = (blocks: ReturnType<typeof leafBlocks>, selector: string) =>
  blocks
    .filter((block) => flat(block.selector) === selector)
    .map((block) => block.body)
    .join(' ');
const bodiesMatching = (blocks: ReturnType<typeof leafBlocks>, pattern: RegExp) =>
  blocks
    .filter((block) => pattern.test(flat(block.selector)))
    .map((block) => block.body)
    .join(' ');

describe('the page title lives in the top frame', () => {
  it('hides the in-page heading block, with its eyebrow and rule, when the shell shows the title', () => {
    expect(bodyOf(globals, '.app-shell.has-frame-title .portal-heading')).toMatch(/display:\s*none/);
  });

  it('keeps the title to one line and the phone to the title only', () => {
    expect(bodyOf(globals, '.app-frame-title h1')).toMatch(/white-space:\s*nowrap/);
    expect(bodyOf(globals, '.app-frame-title h1')).toMatch(/text-overflow:\s*ellipsis/);
    expect(bodyOf(globals, '.app-frame-title p')).toMatch(/text-overflow:\s*ellipsis/);
    expect(bodiesMatching(globals, /^\.app-frame-title p$/)).toMatch(/display:\s*none/);
  });
});

describe('the guide floats and takes no room in the page', () => {
  it('is fixed, with no margin that would push the page down', () => {
    const card = bodyOf(parts, '.guide-strip');
    expect(card).toMatch(/position:\s*fixed/);
    expect(card).not.toMatch(/margin-block-end/);
    expect(card).toMatch(/box-shadow:\s*var\(--shadow\)/);
  });

  it('keeps the restore control a small floating button, under the top frame', () => {
    expect(bodiesMatching(parts, /^\.guide-restore$/)).toMatch(/position:\s*fixed/);
    expect(bodyOf(parts, '.guide-strip')).toMatch(/z-index:\s*40/);
    expect(bodyOf(globals, '.app-topbar')).toMatch(/z-index:\s*55/);
  });
});

describe('shared controls reach the touch target', () => {
  it('defines the 44px token and uses it for the shared buttons, links used as buttons and selects', () => {
    expect(bodiesMatching(globals, /^:root$/)).toMatch(/--touch-target:\s*44px/);
    const shared = bodiesMatching(globals, /^\.app-shell\[data-skin\] :where\(\.primary-command, \.secondary-command/);
    expect(shared).toMatch(/min-block-size:\s*var\(--touch-target\)/);
    expect(bodiesMatching(globals, /\.portal-page, \.founder-page\) :where\(button, select, summary\)/)).toMatch(
      /min-block-size:\s*var\(--touch-target\)/
    );
    expect(bodyOf(globals, 'select.select-control')).toMatch(/min-block-size:\s*var\(--touch-target\)/);
  });

  it('gives a disabled button one recognisable style that is not a flat grey block', () => {
    const disabled = bodiesMatching(globals, /:is\(:disabled, \[aria-disabled="true"\]\)$/);
    expect(disabled).toMatch(/border:\s*1px dashed var\(--line\)/);
    expect(disabled).toMatch(/background:\s*transparent/);
    expect(disabled).toMatch(/cursor:\s*not-allowed/);
  });

  it('keeps the Founder template free of a touch target of its own', () => {
    expect(bodiesMatching(founder, /founder-toolbar/)).not.toMatch(/\d+px/);
  });
});

describe('the Founder template', () => {
  it('has one page width, taken from a token', () => {
    expect(bodyOf(founder, '.founder-page')).toMatch(/var\(--page-width\)/);
  });

  it('gives the template card and the platform section card one look', () => {
    const selector = founder.find((block) =>
      /^\.founder-card, \.founder-page \.workbench-section/.test(flat(block.selector))
    );
    expect(selector?.body).toMatch(/border-radius:\s*var\(--radius-m\)/);
    expect(selector?.body).toMatch(/padding:\s*var\(--space-4\)/);
  });
});
