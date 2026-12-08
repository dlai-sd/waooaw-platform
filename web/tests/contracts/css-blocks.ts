// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R011
// Constitutional basis: C-059 (Implementation Traceability)
// One small CSS reader shared by the contract tests of the portal stylesheets.

import { readFileSync } from 'node:fs';
import { join } from 'node:path';

export type Block = { selector: string; body: string };

export function readCss(file: string): string {
  return readFileSync(join(process.cwd(), file), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
}

// Leaf rules only: a block with no nested block. @media and @keyframes wrappers are skipped, their rules are kept.
export function leafBlocks(css: string): Block[] {
  const blocks: Block[] = [];
  const stack: number[] = [];
  for (let index = 0; index < css.length; index += 1) {
    const char = css[index];
    if (char === '{') stack.push(index);
    else if (char === '}') {
      const open = stack.pop();
      if (open === undefined) throw new Error('Unbalanced CSS: an unexpected closing brace');
      const inner = css.slice(open + 1, index);
      if (!inner.includes('{')) {
        const before = css.slice(0, open);
        const selector = before.slice(Math.max(before.lastIndexOf('}'), before.lastIndexOf('{')) + 1).trim();
        blocks.push({ selector, body: inner });
      }
    }
  }
  if (stack.length > 0) throw new Error('Unbalanced CSS: a block is never closed');
  return blocks;
}

// Splits a selector list at commas that are not inside :is(...) or other parentheses.
export function topLevelParts(selector: string): string[] {
  const parts: string[] = [];
  let level = 0;
  let current = '';
  for (const char of selector) {
    if (char === '(') level += 1;
    if (char === ')') level -= 1;
    if (char === ',' && level === 0) {
      parts.push(current.trim());
      current = '';
    } else current += char;
  }
  parts.push(current.trim());
  return parts;
}

export const hasColourLiteral = (body: string) => /#[0-9a-f]{3,8}\b|rgba?\(|hsla?\(/i.test(body);
