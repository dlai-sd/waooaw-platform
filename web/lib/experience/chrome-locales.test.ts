// covers M07-A05-01, M07-A05-02 (chrome and structured-label audit across the eleven locales; see capture/chrome-localisation.md)
import { messages } from '@/lib/i18n';
import { supportedLocales } from '@/lib/preferences';
import { composerCopy, composerCopyFor } from './composer/composer-copy';
import { composerChromeKeys, shellChromeKeys, tileChromeKeys } from './chrome-locales';
import { experienceCopy } from './copy';
import { acquisitionCopy } from './acquisition/copy';
import { inductionCopy } from './induction/copy';

const others = supportedLocales.filter((locale) => locale !== 'en');
const english = experienceCopy('en').copy;
const englishInduction = inductionCopy('en').copy;
const nonLatin = /[^\u0020-\u024F\s\p{P}\p{S}\d]/u;

function audited(locale: string) {
  const shell = experienceCopy(locale).copy;
  const composer = composerCopyFor(locale);
  const tiles = inductionCopy(locale).copy;
  return [
    ...shellChromeKeys.map((key) => ({ id: `shell.${key}`, text: shell[key], source: english[key] })),
    { id: 'shell.retry', text: shell.retry, source: english.retry },
    ...composerChromeKeys.map((key) => ({ id: `composer.${key}`, text: composer[key], source: composerCopy[key] })),
    ...tileChromeKeys.map((key) => ({ id: `tiles.${key}`, text: tiles[key], source: englishInduction[key] })),
  ];
}

describe('chrome and structured labels are localised in all ten non-English locales (M07-A05-01, M07-A05-02)', () => {
  it.each(others)('%s: every audited key is non-empty, translated and in the locale script', (locale) => {
    const rows = audited(locale);
    expect(rows).toHaveLength(shellChromeKeys.length + 1 + composerChromeKeys.length + tileChromeKeys.length);
    const bad = rows.filter(
      (row) =>
        !row.text.trim() ||
        (row.text === row.source && !/^(Enter|DiMaP)/.test(row.text)) ||
        // composer/placeholder keys embed the product name; the surrounding words must still be in script
        !nonLatin.test(row.text)
    );
    expect(bad.map((row) => row.id)).toEqual([]);
  });

  it.each(others)('%s: retry reuses the existing i18n wording', (locale) => {
    expect(experienceCopy(locale).copy.retry).toBe(messages[locale].tryAgain);
  });

  it('English is untouched and has no fallback; other locales keep the stated fallback for narrative copy', () => {
    expect(experienceCopy('en').translated).toBe(true);
    for (const locale of others) expect(experienceCopy(locale).translated).toBe(false);
  });

  it('records the untranslated narrative remainder per locale', () => {
    const narrative = [
      ...Object.keys(inductionCopy('en').copy).filter((key) => !(tileChromeKeys as readonly string[]).includes(key)),
      ...Object.keys(acquisitionCopy('en').copy),
      ...Object.keys(composerCopy).filter((key) => !(composerChromeKeys as readonly string[]).includes(key)),
      ...Object.keys(english).filter((key) => !(shellChromeKeys as readonly string[]).includes(key) && key !== 'retry'),
    ];
    // eslint-disable-next-line no-console
    console.info(`narrative keys left in English per locale (${narrative.length}): ${narrative.join(', ')}`);
    expect(narrative.length).toBeGreaterThan(0);
  });
});
