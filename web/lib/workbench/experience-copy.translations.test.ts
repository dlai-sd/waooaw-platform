/** @jest-environment node */
import { experienceEnglish } from './experience-copy.en';
import { experienceTranslations } from './experience-copy.translations';

const placeholders = ['{name}', '{family}', '{n}', '{total}', '{title}', '{tab}', '{goal}'];
const englishEntries = Object.entries(experienceEnglish);

describe('experience translations', () => {
  it.each(Object.entries(experienceTranslations))('%s is complete and keeps placeholders', (_locale, copy) => {
    expect(Object.keys(copy).sort()).toEqual(Object.keys(experienceEnglish).sort());
    for (const [key, english] of englishEntries) {
      const value = (copy as Record<string, string>)[key];
      expect(value.trim()).not.toBe('');
      for (const token of placeholders.filter((candidate) => english.includes(candidate))) {
        expect(value).toContain(token);
      }
      if (english.split(/\s+/).length > 3) {
        expect(value).not.toBe(english);
      }
    }
  });
});
