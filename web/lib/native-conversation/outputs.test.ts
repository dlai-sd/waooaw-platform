// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1, §6.2, §6.6 (WC220-R059, WC220-R060, WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { mergeDeclaration, nativeEntryAvailable, parseOutputsResponse } from './outputs';
import { formatPrice, inclusionsOf, parsePackages } from './packages';

const puzzle: OutputDeclaration = {
  outputId: '01',
  componentId: 'induction',
  componentKind: 'PUZZLE',
  kindVersion: 1,
  data: {},
};

describe('the outputs answer', () => {
  it('reads the server tab words and opens Operation only on READY', () => {
    const locked = parseOutputsResponse({
      outputs: [],
      switchOn: true,
      tabs: { induct: 'OPEN', goals: 'OPEN', operations: 'LOCKED' },
    });
    expect(locked?.tabs.operations.open).toBe(false);
    const ready = parseOutputsResponse({
      outputs: [],
      switchOn: true,
      tabs: { induct: 'APPROVED', goals: 'CONFIRMED', operations: 'READY' },
    });
    expect(ready?.tabs.induct.state).toBe('APPROVED');
    expect(ready?.tabs.goals.state).toBe('CONFIRMED');
    expect(ready?.tabs.operations.open).toBe(true);
  });

  it('refuses an answer without an outputs list and drops a malformed declaration', () => {
    expect(parseOutputsResponse({ tabs: {} })).toBeNull();
    expect(parseOutputsResponse({ outputs: [puzzle, { outputId: 3 }], tabs: {} })?.outputs).toHaveLength(1);
  });

  it('shows the second entry only with the switch on and the puzzle declared', () => {
    const answer = (extra: Record<string, unknown>) => parseOutputsResponse({ outputs: [], tabs: {}, ...extra });
    expect(nativeEntryAvailable(null)).toBe(false);
    expect(nativeEntryAvailable(answer({ switchOn: false, outputs: [puzzle] }))).toBe(false);
    expect(nativeEntryAvailable(answer({ switchOn: true, outputs: [puzzle] }))).toBe(true);
    expect(nativeEntryAvailable(answer({ switchOn: true, catalogue: [] }))).toBe(false);
    expect(
      nativeEntryAvailable(answer({ switchOn: true, catalogue: [{ componentId: 'a', componentKind: 'PUZZLE' }] }))
    ).toBe(true);
  });

  it('keeps the newer declaration when an older one arrives late', () => {
    const newer = { ...puzzle, outputId: '02' };
    expect(mergeDeclaration([newer], puzzle)).toEqual([newer]);
    expect(mergeDeclaration([puzzle], newer)).toEqual([newer]);
  });
});

describe('packages from the pricing source', () => {
  const list = parsePackages({
    items: [
      {
        packageCode: 'B',
        displayName: 'Second',
        priceInclGstPaise: 200,
        components: [
          { componentId: 'p', label: 'Posts', quantity: 8, cadence: 'MONTHLY' },
          { componentId: 'q', label: 'Boosts', quantity: 2, cadence: 'MONTHLY' },
        ],
      },
      {
        packageCode: 'A',
        displayName: 'First',
        priceInclGstPaise: 100,
        components: [{ componentId: 'p', label: 'Posts', quantity: 4, cadence: 'MONTHLY' }],
      },
      { packageCode: 'X', displayName: 'No price' },
    ],
  });

  it('orders by price and drops an entry the source did not price', () => {
    expect(list.map((item) => item.packageCode)).toEqual(['A', 'B']);
  });

  it('names the previous package once and lists only what is new or larger', () => {
    expect(inclusionsOf(undefined, list[0]).includes).toBeNull();
    const second = inclusionsOf(list[0], list[1]);
    expect(second.includes).toBe('First');
    expect(second.own.map((item) => item.componentId)).toEqual(['p', 'q']);
  });

  it('formats the pricing source number for the reader', () => {
    expect(formatPrice(null, 'en')).toBe('');
    expect(formatPrice(list[0].priceInclGstPaise, 'en')).toContain('1');
  });
});
