/** @jest-environment node */

// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R003, WC202-R004, WC202-R006, WC202-R007
// Implements: architecture/reference/ux/customer-portal-layout-choices-amendment.md M2, M3, M5, M6
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { leafBlocks, readCss } from './css-blocks';

const source = readCss('app/layout-parts.css');
const blocks = leafBlocks(source);
const global = leafBlocks(readCss('app/globals.css'));
const flat = (selector: string) => selector.replace(/\s+/g, ' ').replace(/\( /g, '(').replace(/ \)/g, ')');
const bodyOf = (selector: string) =>
  blocks
    .filter((block) => flat(block.selector) === selector)
    .map((block) => block.body)
    .join(' ');
const zIndexOf = (body: string) => Number(body.match(/z-index:\s*(\d+)/)?.[1] ?? Number.NaN);
const topBarLayer = zIndexOf(global.find((block) => block.selector === '.app-topbar')?.body ?? '');

describe('no layout choice covers Emergency Stop, which lives in the top bar (M2)', () => {
  it('knows the top bar layer', () => {
    expect(topBarLayer).toBeGreaterThan(0);
  });

  it('keeps every dock and edit-surface layer below the top bar', () => {
    const layered = blocks.filter(
      (block) => /edit-surface|persistent-conversation/.test(block.selector) && /z-index/.test(block.body)
    );
    expect(layered.length).toBeGreaterThanOrEqual(3);
    for (const block of layered)
      expect([block.selector, zIndexOf(block.body) < topBarLayer]).toEqual([block.selector, true]);
  });

  it('starts the side panel and the pop-up under the top bar', () => {
    expect(bodyOf('.edit-surface[data-edit="panel"]')).toMatch(/inset-block:\s*var\(--topbar-height, 0px\) 0/);
    expect(bodyOf('.edit-surface[data-edit="modal"]')).toMatch(/inset-block:\s*var\(--topbar-height, 0px\) 0/);
  });

  it('anchors the bottom dock to the bottom edge and never to the top', () => {
    const dock = bodyOf(
      '.app-shell-customer[data-dock="bottom"] .persistent-conversation:not([data-variant="workbench"])'
    );
    expect(dock).toMatch(/inset-block-end:\s*0/);
    expect(dock).not.toMatch(/inset-block-start|inset-block:|\btop:/);
  });
});

describe('the bottom dock (M3)', () => {
  it('applies only to wide screens, so phones keep their full-height sheet', () => {
    const media = source.indexOf('@media (min-width: 900px)');
    expect(media).toBeGreaterThan(-1);
    expect(source.slice(0, media)).not.toMatch(/data-dock="bottom"/);
    expect(source.slice(media)).toMatch(/data-dock="bottom"/);
  });

  it('leaves the workbench on its own right-hand rail', () => {
    const rules = blocks.filter(
      (block) => /data-dock="bottom"/.test(block.selector) && /persistent-conversation/.test(block.selector)
    );
    expect(rules.length).toBeGreaterThan(0);
    for (const rule of rules) expect(rule.selector).toContain(':not([data-variant="workbench"])');
  });

  it('keeps room beneath the page so nothing hides under the drawer', () => {
    const page = blocks.find((block) => /data-dock="bottom"\]:has\(/.test(block.selector));
    expect(page?.body).toMatch(/padding-block-end:\s*var\(--dock-bottom-height\)/);
    expect(page?.body).toMatch(/grid-template-columns:\s*var\(--nav-width\) minmax\(0, 1fr\)/);
  });
});

describe('guide only removes the conversation (M3)', () => {
  it('hides the launcher, the dock, the scrim, the page action and the top-bar buttons', () => {
    const rule = blocks.find((block) => /data-voice="guide"\] :is\(/.test(flat(block.selector)));
    expect(rule?.body).toMatch(/display:\s*none/);
    for (const part of [
      'conversation-launcher',
      'persistent-conversation',
      'conversation-scrim',
      'context-conversation-action',
      'layout-tools',
    ]) {
      expect(rule?.selector).toContain(part);
    }
  });
});

describe('the edit surface shows one markup three ways (M6)', () => {
  it('has a rule for each presentation', () => {
    for (const style of ['inline', 'panel', 'modal']) {
      expect(bodyOf(`.edit-surface[data-edit="${style}"]`)).toMatch(/position:/);
    }
  });

  it('keeps a visible focus ring', () => {
    expect(bodyOf('.edit-surface:focus-visible, .edit-surface-title:focus-visible')).toMatch(
      /outline:\s*3px solid var\(--color-focus\)/
    );
  });
});

describe('the guide and the steps keep targets and focus (M4, M5)', () => {
  it('gives guide and step buttons a 44px target and a focus ring', () => {
    expect(bodyOf('.guide-strip-actions button, .guide-restore')).toMatch(/min-block-size:\s*44px/);
    expect(bodyOf('.section-steps-bar button')).toMatch(/min-block-size:\s*44px/);
    expect(source).toMatch(/\.guide-restore:focus-visible/);
    expect(bodyOf('.section-steps-bar button:focus-visible')).toMatch(/outline:\s*3px solid var\(--color-focus\)/);
  });

  it('colours the guide with the accent tokens only, never a status colour', () => {
    const guide = blocks
      .filter((block) => /guide-strip|guide-restore|section-steps/.test(block.selector))
      .map((block) => block.body)
      .join(' ');
    expect(guide).not.toMatch(/var\(--(green|orange|color-error|stop|color-override)\)/);
  });
});
