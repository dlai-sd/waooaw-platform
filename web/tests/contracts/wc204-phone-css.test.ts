/** @jest-environment node */

// Implements: work-contracts/WC-204-demo-walk-defects-and-landing-polish.md WC204-R001, WC204-R002, WC204-R005, WC204-R007
// Implements: architecture/reference/ux/customer-portal-polish-amendment.md P2, P3
// Constitutional basis: C-001 (Human Override), C-059 (Implementation Traceability)

import { leafBlocks, readCss } from './css-blocks';

const globals = readCss('app/globals.css');
const parts = readCss('app/layout-parts.css');
const skins = readCss('app/skins.css');
const partBlocks = leafBlocks(parts);
const bodyOf = (blocks: ReturnType<typeof leafBlocks>, selector: string) =>
  blocks
    .filter((block) => block.selector.replace(/\s+/g, ' ') === selector)
    .map((block) => block.body)
    .join(' ');
const after = (source: string, marker: string) => source.slice(source.indexOf(marker));

describe('the phone menu can be seen (WC204-R001, defect 1)', () => {
  it('never hides the whole side navigation by a rule that beats the opened menu', () => {
    const hiding = leafBlocks(globals).filter(
      (block) => block.selector === '.side-navigation' && /display:\s*none/.test(block.body)
    );
    expect(hiding).toEqual([]);
  });

  it('still hides the menu until it is asked for', () => {
    expect(bodyOf(leafBlocks(globals), '.side-navigation:not([data-expanded="true"])')).toMatch(/display:\s*none/);
  });
});

describe('the top bar fits a 360px phone (WC204-R001, defect 1)', () => {
  const phone = after(parts, '@media (max-width: 599px)');
  const blocks = leafBlocks(phone.slice(0, phone.indexOf('/* The look panel')));

  it('takes two rows, with Emergency Stop and Account on the second', () => {
    expect(bodyOf(blocks, '.app-topbar')).toMatch(/flex-wrap:\s*wrap/);
    expect(bodyOf(blocks, '.app-topbar-end')).toMatch(/flex:\s*1 0 100%/);
    expect(bodyOf(blocks, '.app-shell-customer, .app-shell-founder')).toMatch(/--topbar-height:\s*116px/);
  });

  it('keeps the logo from being squeezed under the menu button', () => {
    expect(bodyOf(blocks, '.app-topbar .brand-link')).toMatch(/flex:\s*0 0 auto/);
  });

  it('shows only the model picker icon, and keeps its name for a screen reader', () => {
    const label = bodyOf(blocks, '.model-picker-button span');
    expect(label).toMatch(/clip:\s*rect\(0, 0, 0, 0\)/);
    expect(label).not.toMatch(/display:\s*none/);
  });

  it('never touches Emergency Stop', () => {
    expect(phone).not.toMatch(/stop-control/);
  });
});

describe('the dock move button is for wide screens only (WC204-R001)', () => {
  it('is hidden below 900px', () => {
    expect(parts).toMatch(/@media \(max-width: 899px\) \{\s*\.layout-move \{\s*display: none;/);
  });
});

describe('the welcome and the look panel look right (WC204-R002, defect 2)', () => {
  it('gives the swatches their own colour by a rule that beats the generic studio button', () => {
    const swatches = leafBlocks(skins).filter(
      (block) => /skin-swatch/.test(block.selector) && !/:not\(/.test(block.selector)
    );
    expect(swatches.length).toBeGreaterThan(0);
    for (const block of swatches) expect(block.selector).toMatch(/^\.skin-studio \.skin-swatch/);
    expect(bodyOf(leafBlocks(skins), '.skin-studio .skin-swatch')).toMatch(/background:\s*var\(--swatch\)/);
  });

  it('draws the pop-up backdrop from the page colour, so it is dark on a dark theme', () => {
    const modal = bodyOf(partBlocks, '.edit-surface[data-edit="modal"]');
    expect(modal).toMatch(/var\(--paper\)/);
    expect(modal).not.toMatch(/var\(--ink\)/);
  });

  it('keeps the look panel heading below the top bar', () => {
    expect(bodyOf(partBlocks, '.look-menu-panel')).toMatch(
      /max-block-size:\s*calc\(100dvh - var\(--topbar-height, 72px\)/
    );
  });

  it('shows the welcome with the same buttons as the look panel, without a card around them', () => {
    expect(bodyOf(partBlocks, '.app-shell[data-skin] .look-welcome.skin-studio')).toMatch(/border:\s*0/);
  });
});

describe('a phone sheet stops above the bottom menu (WC204-R005, defect 5)', () => {
  it('leaves the 72px bottom navigation uncovered', () => {
    expect(bodyOf(partBlocks, '.edit-surface[data-edit="panel"]')).toMatch(/inset-block-end:\s*72px/);
    expect(bodyOf(partBlocks, '.edit-surface[data-edit="modal"]')).toMatch(/inset-block-end:\s*72px/);
    expect(globals).toMatch(/\.bottom-navigation \{[^}]*height:\s*72px/);
  });
});

describe('landing cards follow the 02 Tune card (WC204-R007, defect 7)', () => {
  const home = leafBlocks(readCss('app/(public)/public-home.css'));
  const cards = ['.pm-expert', '.pm-surface', '.pm-surface-chat', '.pm-surface-web', '.pm-rule'];

  it('draws no coloured outline on a card in sections 01, 03 and 04', () => {
    for (const selector of cards) expect(bodyOf(home, selector)).not.toMatch(/border(-color)?:[^;]*color-mix/);
  });

  it('gives each a solid panel and the soft shadow of the tune card', () => {
    for (const selector of ['.pm-expert', '.pm-surface', '.pm-rule']) {
      expect(bodyOf(home, selector)).toMatch(/border:\s*1px solid var\(--public-line\)/);
      expect(bodyOf(home, selector)).toMatch(/box-shadow:\s*0 \d+px \d+px color-mix/);
    }
    expect(bodyOf(home, '.pm-tune')).toMatch(/box-shadow:\s*0 24px 64px/);
  });
});
