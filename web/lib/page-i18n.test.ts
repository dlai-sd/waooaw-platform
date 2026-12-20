// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-059, C-063, C-101

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { getMessages, messages } from './i18n';
import { fillPage, pageCopy, pageCopyCatalogues, plainCode } from './page-i18n';
import { supportedLocales } from './preferences';

const root = join(__dirname, '..');
const brandWords = /WAOOAW|\bAI\b|Razorpay|UPI|GST|WhatsApp|Facebook|YouTube|LinkedIn|Google/g;
const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((match) => match[1]).sort();

describe('every message key exists in English, Hindi and Marathi (WC222-R005)', () => {
  it('has the same keys in the main table for all eleven locales', () => {
    const keys = Object.keys(messages.en).sort();
    for (const locale of supportedLocales) expect(Object.keys(getMessages(locale)).sort()).toEqual(keys);
  });

  it('has the same page keys in en, hi and mr, each filled, with the same placeholders', () => {
    const english = pageCopyCatalogues.en as Record<string, unknown>;
    for (const language of ['hi', 'mr'] as const) {
      const words = pageCopyCatalogues[language] as Record<string, unknown>;
      expect(Object.keys(words).sort()).toEqual(Object.keys(english).sort());
      for (const [key, value] of Object.entries(words)) {
        if (key === 'codes') continue;
        expect(typeof value).toBe('string');
        expect((value as string).trim().length).toBeGreaterThan(0);
        expect(placeholders(value as string)).toEqual(placeholders(english[key] as string));
      }
    }
  });

  it('leaves no English in Hindi or Marathi except names and brands', () => {
    for (const language of ['hi', 'mr'] as const) {
      const words = pageCopyCatalogues[language] as Record<string, unknown>;
      for (const [key, value] of Object.entries(words)) {
        if (key === 'dateLocale') continue;
        const lines = key === 'codes' ? Object.values(value as Record<string, string>) : [value as string];
        for (const line of lines) {
          const rest = line.replace(brandWords, '').replace(/\{\w+\}/g, '');
          expect({ language, key, rest }).toEqual({ language, key, rest: rest.replace(/[A-Za-z]/g, '') });
        }
      }
    }
  });

  it('is not a copy of the English words', () => {
    const english = pageCopyCatalogues.en as Record<string, unknown>;
    for (const language of ['hi', 'mr'] as const) {
      const words = pageCopyCatalogues[language] as Record<string, unknown>;
      const same = Object.keys(english).filter(
        (key) => key !== 'codes' && key !== 'dateLocale' && words[key] === english[key]
      );
      expect(same).toEqual([]);
    }
  });

  it('shows English for a language without page words, and fills placeholders', () => {
    expect(pageCopy('ta')).toBe(pageCopyCatalogues.en);
    expect(pageCopy('mr-IN')).toBe(pageCopyCatalogues.mr);
    expect(fillPage('{a} and {b}', { a: 1 })).toBe('1 and {b}');
    expect(plainCode(pageCopy('en'), 'TRIAL_ACTIVE')).toBe('trial active');
    expect(plainCode(pageCopy('hi'), 'TRIAL_ACTIVE')).not.toBe('trial active');
  });
});

describe('the customer pages use keys, not English literals (WC222-R005)', () => {
  const files = [
    'app/(application)/alerts/page.tsx',
    'app/(application)/marketplace/page.tsx',
    'app/(application)/professionals/mine/page.tsx',
    'app/(application)/settings/page.tsx',
    'app/(application)/profile/page.tsx',
    'app/(application)/billing/page.tsx',
    'app/(application)/connections/page.tsx',
    'components/acquisition/DisclosureContinuation.tsx',
    'components/portal/AlertInbox.tsx',
    'components/portal/SettingsEditor.tsx',
    'components/portal/ProfileEditor.tsx',
    'components/billing/BillingOverview.tsx',
    'components/billing/InvoiceList.tsx',
    'components/billing/HireProgress.tsx',
  ];
  const english = Object.values(pageCopyCatalogues.en as Record<string, unknown>).filter(
    (value): value is string =>
      typeof value === 'string' && value.length >= 12 && value.includes(' ') && !value.includes('{')
  );

  it.each(files)('%s carries no sentence of the catalogue and no literal title, description or label', (file) => {
    const source = readFileSync(join(root, file), 'utf8').replace(/\/\*[\s\S]*?\*\/|\/\/.*$/gm, '');
    for (const sentence of english) expect(source).not.toContain(sentence);
    expect(source).not.toMatch(/\b(?:title|description|actionLabel)="[A-Za-z]/);
  });
});
