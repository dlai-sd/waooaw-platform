// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.5, §6.6 (WC220-R063, WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const root = join(__dirname, '..', '..');
const walk = (dir: string): string[] =>
  readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? walk(join(dir, entry.name)) : [join(dir, entry.name)]
  );
const sources = (dir: string) => walk(join(root, dir)).filter((file) => /\.(tsx?|css)$/.test(file) && !/\.test\./.test(file));

// Every new file of the AI native conversation and its cards. The tokens live in globals.css, the one place a colour is written.
const newFiles = [
  ...sources('components/native-conversation'),
  ...sources('lib/native-conversation'),
  ...sources('lib/puzzle'),
  join(root, 'app/(application)/native-conversation.css'),
  join(root, 'app/(application)/native-card.css'),
  join(root, 'app/(application)/relationships/[relationshipId]/native/page.tsx'),
];

describe('WC220-R063 no colour literal in the new surface', () => {
  it('scans at least the components, the libraries and both stylesheets', () => {
    expect(newFiles.length).toBeGreaterThan(15);
    expect(newFiles.some((file) => file.endsWith('native-conversation.css'))).toBe(true);
  });

  it.each(newFiles.map((file) => [file.replace(root, '')]))('%s writes no hex, rgb, hsl or named colour', (name) => {
    const text = readFileSync(join(root, name), 'utf8');
    expect(text).not.toMatch(/#[0-9a-fA-F]{3,8}\b(?![-\w])/);
    expect(text).not.toMatch(/\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\(/);
    expect(text).not.toMatch(/:\s*(?:white|black|red|blue|green|orange|yellow|gray|grey)\s*[;}]/);
  });
});

describe('WC220-R064 no price, capacity or enquiry number in a page', () => {
  const cardFiles = [
    ...sources('components/native-conversation'),
    ...sources('lib/native-conversation'),
    join(root, 'app/(application)/marketplace/page.tsx'),
    join(root, 'app/(application)/professionals/mine/page.tsx'),
  ];

  it.each(cardFiles.map((file) => [file.replace(root, '')]))('%s carries no currency amount', (name) => {
    const text = readFileSync(join(root, name), 'utf8');
    expect(text).not.toMatch(/₹\s*\d/);
    expect(text).not.toMatch(/\b(?:Rs\.?|INR)\s*\d/);
    expect(text).not.toMatch(/\b\d{1,3},\d{3}\b/);
    expect(text).not.toMatch(/\b\d+\s*(?:enquir|leads?|bookings?|posts a month|ad boosts)/i);
  });
});
