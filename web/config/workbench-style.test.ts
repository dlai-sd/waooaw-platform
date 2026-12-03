// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R017, R018
// Constitutional basis: C-042 (Plain Business Wording), C-059 (Implementation Traceability)
import { readFileSync } from 'node:fs';
import path from 'node:path';

const read = (name: string) => readFileSync(path.join(process.cwd(), 'app/(application)', name), 'utf8');
const main = read('workbench.css');
const panel = read('workbench-panel.css');
const both = [main, panel];
const declarations = (css: string) => css.split('\n').filter((line) => /^\s+[a-z-]+:/.test(line));

describe('workbench stylesheets follow the workbench UX rules', () => {
  it('contain no hard-coded colour: every colour comes from a token', () => {
    for (const css of both) {
      expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
      expect(css).not.toMatch(/\b(?:rgb|rgba|hsl|hsla)\(/);
    }
  });

  it('size type in steps, never with the viewport, and never below 12px', () => {
    for (const css of both) {
      expect(css).not.toMatch(/clamp\(|\d(?:vw|vmin|vmax)\b/);
      for (const line of declarations(css).filter((entry) => /^\s+font-size:/.test(entry))) {
        const rem = /([\d.]+)rem/.exec(line);
        if (rem) expect(Number(rem[1]) * 16).toBeGreaterThanOrEqual(12);
      }
    }
  });

  it('use logical properties only, so right-to-left layouts mirror', () => {
    const physical =
      /^\s+(?:margin|padding)-(?:left|right|top|bottom):|^\s+(?:left|right|top|bottom):|^\s+border-(?:left|right|top|bottom)(?:-[a-z]+)?:|^\s+(?:min-|max-)?(?:width|height):/;
    for (const css of both) expect(declarations(css).filter((line) => physical.test(line))).toEqual([]);
  });

  it('keep regular weight everywhere except the file name and headings', () => {
    expect(main).toMatch(/\.wb :where\([^)]*\)\s*\{\s*font-weight:\s*400;/);
    const heavy = main.split('\n').filter((line) => /font-weight:\s*[5-9]00/.test(line));
    expect(heavy).toHaveLength(1);
    expect(main.indexOf(heavy[0])).toBeGreaterThan(main.indexOf('.wb-file'));
  });

  it('make the send arrow the only filled blue control in the main area and the panel composer', () => {
    expect(main).not.toMatch(/background:\s*var\(--blue\)/);
    const send = panel.slice(panel.indexOf('.send-command {'));
    expect(send.slice(0, send.indexOf('}'))).toMatch(/background:\s*var\(--blue\)/);
  });

  it('keep every command at least 44px tall', () => {
    for (const selector of ['.wb-count', '.wb-btn']) {
      const block = main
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
});
