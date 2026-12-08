/** @jest-environment node */

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R011, WC205-R013, WC205-R014
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q3, Q5
// Constitutional basis: C-001, C-049, C-059

import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const raw = readFileSync(join(process.cwd(), 'app/(application)/workbench-experience.css'), 'utf8');
const css = raw.replace(/\/\*[\s\S]*?\*\//g, '');
const lines = css.split('\n');

describe('the repainted workbench stylesheet', () => {
  it('writes a colour only in the brand block of the connection cards, and never sets a status colour', () => {
    const literal = /#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(/;
    const offenders = lines.filter(
      (line) =>
        literal.test(line) && !/--brand-|--wx-on-accent: var\(--skin-on-accent, #fff\)|filter: drop-shadow/.test(line)
    );
    expect(offenders).toEqual([]);
    expect(css).not.toMatch(/--(green|orange|blue|stop|color-error|color-override)\s*:/);
  });

  it('keeps the celebration within two seconds and runs it nowhere near Emergency Stop', () => {
    const celebration = css.match(/\.notice-[^{]*\{[^}]*\}/g)?.join(' ') ?? '';
    const durations = [...celebration.matchAll(/animation:[^;]*?(\d+)ms/g)].map((match) => Number(match[1]));
    expect(durations.length).toBeGreaterThan(0);
    for (const duration of durations) expect(duration).toBeLessThanOrEqual(2000);
    expect(css).not.toMatch(/stop-control|emergency/i);
    expect(css).not.toMatch(/position:\s*fixed/);
  });

  it('removes every decorative animation for the system setting, the saved choice and the shell flag', () => {
    expect(raw).toMatch(/@media \(prefers-reduced-motion: reduce\)/);
    expect(raw).toMatch(/:root\[data-motion-choice="reduce"\] \.notice-burst/);
    expect(raw).toMatch(/\.app-shell\[data-reduce-motion="true"\] \.notice-burst/);
    expect(raw).toMatch(/\.wx-token/);
  });

  it('gives a connected platform its brand colour as decoration, in its own block of values', () => {
    expect(raw).toMatch(/--brand-youtube: #ff0000/);
    expect(css).toMatch(
      /\.connections-card\[data-state="connected"\] \{[^}]*border-block-start: 5px solid var\(--brand/
    );
  });

  it('keeps every target of the new controls at least 44 px', () => {
    for (const selector of ['.wx-button', '.wx-tab', '.celebration-switch']) {
      const block = css.match(new RegExp(`${selector.replace('.', '\\.')} \\{[^}]*\\}`))?.[0] ?? '';
      expect(block).toMatch(/min-block-size:\s*44px/);
    }
    expect(css).toMatch(/\.wx-arrow \{[^}]*inline-size:\s*52px/);
  });

  it('never lets a page scroll sideways at narrow widths', () => {
    expect(css).toMatch(/@media \(max-width: 1100px\)[\s\S]*grid-template-columns: 1fr/);
    expect(css).toMatch(/\.wx \{[^}]*min-inline-size:\s*0/);
  });
});
