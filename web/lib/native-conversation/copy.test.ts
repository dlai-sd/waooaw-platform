// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2, §6.6 (WC220-R060, WC220-R064)
// Constitutional basis: C-001, C-042, C-059, C-101

import { connectionCopyCatalogues } from './connection-copy';
import { nativeCopyCatalogues } from './copy';
import { trialCopyCatalogues } from './trial-copy';

// Hindi and Marathi for every customer line of the AI native conversation (WC-221 L-01). The key set of hi and mr is typed to the
// whole English set, so a missing key does not compile; this test also fails on a key that is empty, still in English or has lost
// a placeholder.
const families = {
  native: nativeCopyCatalogues as unknown as Record<string, Record<string, string>>,
  trial: trialCopyCatalogues as unknown as Record<string, Record<string, string>>,
  connection: connectionCopyCatalogues as unknown as Record<string, Record<string, string>>,
};
const BRANDS = /\b(?:WAOOAW|Google|GST|YouTube|WhatsApp|Facebook|Instagram)\b/g;
const placeholders = (text: string) => [...text.matchAll(/\{\w+\}/g)].map((match) => match[0]).sort();

describe.each(Object.entries(families))('%s copy in Hindi and Marathi', (_family, catalogues) => {
  const english = catalogues.en;

  it.each(['hi', 'mr'])('has every English key in %s, translated and with its placeholders', (locale) => {
    const lines = catalogues[locale];
    const missing = Object.keys(english).filter((key) => typeof lines?.[key] !== 'string' || !lines[key].trim());
    expect(missing).toEqual([]);
    const extra = Object.keys(lines).filter((key) => !(key in english));
    expect(extra).toEqual([]);
    const untranslated = Object.keys(english).filter((key) => {
      const words = lines[key].replace(/\{\w+\}/g, '').replace(BRANDS, '');
      return /[A-Za-z]{2,}/.test(words);
    });
    expect(untranslated).toEqual([]);
    const broken = Object.keys(english).filter(
      (key) => placeholders(english[key]).join() !== placeholders(lines[key]).join()
    );
    expect(broken).toEqual([]);
  });
});

describe('the lines WC-221 adds are in all three languages', () => {
  const lines = nativeCopyCatalogues as unknown as Record<string, Record<string, string>>;
  it.each(['reviewMe', 'stoppedBadge', 'stoppedLine', 'stoppedAsk', 'trialPaused', 'boardGroupsLabel', 'founderLine'])(
    '%s',
    (key) => {
      for (const locale of ['en', 'hi', 'mr']) expect(lines[locale][key]).toBeTruthy();
    }
  );
});
