/** @jest-environment node */

// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-03, S-05
// Constitutional basis: C-059 (Implementation Traceability)

import { readFileSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';

// Founder and admin pages draw only from the shared tokens (colour, spacing, radius, text size, touch target). A raw
// colour or a pixel or rem length written in their sources would make a page differ from the others, in one theme or
// both, so this fails on it.
const root = process.cwd();
const folders = ['app/(founder)', 'app/(application)/admin', 'components/founder', 'components/admin'];
const files = ['app/founder-pages.css'];

function sources(directory: string): string[] {
  const found: string[] = [];
  for (const name of readdirSync(directory)) {
    const full = path.join(directory, name);
    if (statSync(full).isDirectory()) found.push(...sources(full));
    else if (/\.(tsx?|css)$/.test(name) && !/\.test\.tsx?$/.test(name) && !name.endsWith('test-data.ts'))
      found.push(full);
  }
  return found;
}

const scanned = [
  ...folders.flatMap((folder) => sources(path.join(root, folder))),
  ...files.map((file) => path.join(root, file)),
];

const colourLiteral = /#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3}(?:[0-9a-fA-F]{2})?)?\b|\brgba?\(|\bhsla?\(/;
// A breakpoint in a media query cannot use a custom property; a 1 to 3 pixel line is a border or a focus ring.
const lengthLiteral = /(?<![\w-])(?:[4-9]|[1-9]\d+)(?:\.\d+)?px\b/;
const remLiteral = /(?<![\w-])(?:0?\.\d+|[1-9]\d*(?:\.\d+)?)r?em\b/;

function codeLines(file: string): Array<[number, string]> {
  return readFileSync(file, 'utf8')
    .split('\n')
    .map((line, index): [number, string] => [index + 1, line])
    .filter(([, line]) => !/^\s*(\/\/|\/\*|\*)/.test(line))
    .map(([index, line]): [number, string] => [
      index,
      line.replace(/\((?:max|min)-(?:width|height):\s*\d+px\)/g, '').replace(/\/\*.*?\*\//g, ''),
    ]);
}

describe('Founder and admin pages use the shared tokens only', () => {
  it('finds the sources it is meant to scan', () => {
    expect(scanned.length).toBeGreaterThan(40);
    expect(scanned.some((file) => file.endsWith('founder-pages.css'))).toBe(true);
    expect(scanned.some((file) => file.endsWith(path.join('founder', 'FounderSwitches.tsx')))).toBe(true);
  });

  it('writes no colour literal (#hex, rgb(), hsl())', () => {
    const found = scanned.flatMap((file) =>
      codeLines(file)
        .filter(([, line]) => colourLiteral.test(line))
        .map(([index, line]) => `${path.relative(root, file)}:${index}: ${line.trim()}`)
    );
    expect(found).toEqual([]);
  });

  it('writes no pixel length of its own (a 1 to 3 pixel line and a breakpoint are allowed)', () => {
    const found = scanned.flatMap((file) =>
      codeLines(file)
        .filter(([, line]) => lengthLiteral.test(line))
        .map(([index, line]) => `${path.relative(root, file)}:${index}: ${line.trim()}`)
    );
    expect(found).toEqual([]);
  });

  it('writes no rem or em spacing in the Founder stylesheets', () => {
    const stylesheets = scanned.filter((file) => file.endsWith('.css'));
    expect(stylesheets.length).toBeGreaterThanOrEqual(2);
    const found = stylesheets.flatMap((file) =>
      codeLines(file)
        .filter(([, line]) => remLiteral.test(line))
        .map(([index, line]) => `${path.relative(root, file)}:${index}: ${line.trim()}`)
    );
    expect(found).toEqual([]);
  });
});
