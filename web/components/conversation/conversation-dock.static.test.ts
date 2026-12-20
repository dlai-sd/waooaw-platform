// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows G-20, S-02, G-13, J-02
// Constitutional basis: C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { conversationCatalogues, conversationCopy, restartText, unavailableText } from './conversation-copy';

const root = join(__dirname, '..', '..');
const read = (file: string) => readFileSync(join(root, file), 'utf8');

// What a customer must never read: a reason code, a state name, or any ALL_CAPS_WITH_UNDERSCORES word.
const internalCodes = [/NO_ACCEPTED_SKILL/, /STOPPED_EMERGENCY/, /TRIAL_EXPIRED/, /\b[A-Z]{2,}(?:_[A-Z0-9]+)+\b/];

describe('the conversation words in English, Hindi and Marathi', () => {
  const english = conversationCatalogues.en;
  const keys = Object.keys(english) as Array<keyof typeof english>;

  it.each(['hi', 'mr'] as const)('%s has every English sentence, filled and not copied from English', (language) => {
    const catalogue = conversationCatalogues[language];
    expect(Object.keys(catalogue).sort()).toEqual([...keys].sort());
    for (const key of keys) {
      expect(catalogue[key].trim()).not.toBe('');
      expect(catalogue[key]).not.toBe(english[key]);
      // A placeholder written in English must survive the translation, or the sentence would lose its tile or number.
      expect(catalogue[key].match(/\{\w+\}/g)?.sort()).toEqual(english[key].match(/\{\w+\}/g)?.sort());
    }
  });

  it.each(['en', 'hi', 'mr'] as const)('%s prints no internal code', (language) => {
    for (const text of Object.values(conversationCatalogues[language]))
      for (const pattern of internalCodes) expect(text).not.toMatch(pattern);
  });

  it.each(['NO_ACCEPTED_SKILL', 'STOPPED_EMERGENCY', 'TRIAL_EXPIRED', 'SOME_NEW_REASON', undefined])(
    'turns the reason %s into a sentence without the code',
    (reason) => {
      for (const language of ['en', 'hi', 'mr']) {
        const copy = conversationCopy(language);
        const sentence = unavailableText(copy, reason);
        expect(sentence.trim()).not.toBe('');
        for (const pattern of internalCodes) expect(sentence).not.toMatch(pattern);
      }
    }
  );

  it('says who can restart stopped work only when it is known', () => {
    expect(restartText(english, 'owner')).toBe(english.stoppedOwner);
    expect(restartText(english, 'support')).toBe(english.stoppedSupport);
    expect(restartText(english, undefined)).toBe(english.stoppedSupport);
  });
});

describe('the conversation pane source', () => {
  const strip = (file: string) => read(file).replace(/\/\/.*$/gm, '');

  it('never shows a reason code beside the composer message', () => {
    const source = strip('components/conversation/ConversationExperience.tsx');
    expect(source).not.toMatch(/Reason:\s*\{/);
    expect(source).not.toMatch(/'No accepted Skills are available/);
  });

  it('prints no hex, rgb, hsl or named colour in the dock stylesheet', () => {
    const css = read('app/(application)/conversation-dock.css');
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b(?![-\w])/);
    expect(css).not.toMatch(/\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\(/);
    expect(css).not.toMatch(/:\s*(?:white|black|red|blue|green|orange|yellow|gray|grey)\s*[;}]/);
  });

  it('moves only when the customer allows motion', () => {
    const css = read('app/(application)/conversation-dock.css');
    const outside = css.replace(/@media[^{]*prefers-reduced-motion: no-preference[^{]*\{[\s\S]*$/, '');
    expect(outside).not.toMatch(/animation\s*:|transition\s*:|@keyframes/);
    expect(css).toMatch(/prefers-reduced-motion: no-preference/);
  });

  it('docks to the visible height and keeps the sheet to 85 dvh', () => {
    const css = read('app/(application)/conversation-dock.css');
    expect(css).toMatch(/block-size: calc\(100dvh - var\(--topbar-height, 0px\)\)/);
    expect(css).toMatch(/max-block-size: 85dvh/);
    expect(css).toMatch(/env\(safe-area-inset-bottom/);
  });
});
