// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003
// Constitutional basis: C-001, C-059, C-101
// Constitutional basis: C-059, C-063, C-101

import { createHash } from 'node:crypto';
import {
  PUBLIC_NOTICE_SCOPE,
  PUBLIC_NOTICE_VERSION,
  type NoticeLanguage,
  buildPublicNotice,
  noticeDigest,
  noticeLanguage,
  noticeWords,
  normaliseWebsite,
  publicNoticeCatalogues,
  readPublicNotice,
} from '@/lib/public-notice';
import { registrationWhyCatalogues } from '@/lib/registration-why-copy';
import { sha256Hex } from '@/lib/sha256';

const languages: NoticeLanguage[] = ['en', 'hi', 'mr'];

describe('sha256Hex', () => {
  it.each([
    ['', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'],
    ['abc', 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'],
    ['The quick brown fox jumps over the lazy dog', 'd7a8fbb307d7809469ca9abcb0082e4f8d5651e46d3cdb762d02d0bf37c9e592'],
    // 56 bytes: the padding spills into a second block.
    [
      'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq',
      '248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1',
    ],
  ])('matches the standard digest of %j', (text, digest) => {
    expect(sha256Hex(text)).toBe(digest);
  });

  it('agrees with the platform crypto on the words of every notice, in any script', () => {
    for (const language of languages) {
      const text = noticeWords(language).join('\n');
      expect(sha256Hex(text)).toBe(createHash('sha256').update(text, 'utf8').digest('hex'));
    }
  });
});

describe('the public-observation notice as data', () => {
  it.each(languages)(
    'keeps a stable digest of exactly the %s words shown, in the shape the platform accepts',
    (language) => {
      const digest = noticeDigest(language);
      expect(digest).toMatch(/^sha256:[0-9a-f]{64}$/);
      expect(digest).toBe(noticeDigest(language));
      expect(digest).toBe(
        `sha256:${createHash('sha256').update(noticeWords(language).join('\n'), 'utf8').digest('hex')}`
      );
    }
  );

  it('is a different notice in each language, and one changed word is a different digest', () => {
    expect(new Set(languages.map(noticeDigest)).size).toBe(languages.length);
    const words = noticeWords('en');
    const changed = [...words.slice(0, -1), `${words.at(-1)} `].join('\n');
    expect(`sha256:${sha256Hex(changed)}`).not.toBe(noticeDigest('en'));
  });

  it('has a version the platform accepts and the same parts in every language', () => {
    expect(PUBLIC_NOTICE_VERSION).toMatch(/^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$/);
    expect([...PUBLIC_NOTICE_SCOPE]).toEqual(['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES']);
    for (const language of languages) {
      const text = publicNoticeCatalogues[language];
      expect(Object.keys(text).sort()).toEqual(Object.keys(publicNoticeCatalogues.en).sort());
      expect(text.items).toHaveLength(publicNoticeCatalogues.en.items.length);
      for (const word of noticeWords(language)) expect(word.trim().length).toBeGreaterThan(10);
      if (language !== 'en') expect(noticeWords(language)).not.toEqual(noticeWords('en'));
    }
  });

  it('is written without the second person, and the Hindi and Marathi words are the owner’s own', () => {
    const everything = (language: NoticeLanguage) => {
      const { lead, items, foot, terms } = publicNoticeCatalogues[language];
      return [
        lead,
        ...items,
        foot,
        ...Object.values(terms),
        ...Object.values(registrationWhyCatalogues[language] ?? {}),
      ];
    };
    for (const line of everything('en')) expect(line).not.toMatch(/\byou(?:r|rs|rself|rselves)?\b/i);
    for (const line of everything('hi'))
      expect(line).not.toMatch(/(?:^|\s)(?:आप|आपका|आपकी|आपके|तुम|तुम्हारा|तुम्हारी)(?=\s|[,।.]|$)/);
    for (const line of everything('mr')) expect(line).not.toMatch(/(?:^|\s)(?:तुम्ही|तुमचा|तुमची|तुमचे|तू|तुझा)(?=\s|[,।.]|$)/);
  });

  it('states what is read, that it is read-only, and that nothing is posted, sent or spent', () => {
    const text = noticeWords('en').join(' ');
    expect(text).toMatch(/my website, my public profiles and the public pages of nearby businesses/);
    expect(text).toMatch(/only reads/);
    expect(text).toMatch(/posts nothing, sends nothing and spends nothing/);
    expect(text).toMatch(/information, never as instructions/);
  });

  it('gives the terms sentence around its two links in every language, for a trial and for a hire', () => {
    for (const language of languages) {
      const { terms } = publicNoticeCatalogues[language];
      for (const part of Object.values(terms)) expect(part.trim().length).toBeGreaterThan(0);
    }
    expect(publicNoticeCatalogues.en.terms.betweenTrial).toMatch(/Trial/);
    expect(publicNoticeCatalogues.en.terms.betweenHire).toMatch(/Hire/);
  });

  it('says in every registration language why a field is asked', () => {
    for (const language of languages) {
      const why = registrationWhyCatalogues[language];
      expect(Object.keys(why ?? {}).sort()).toEqual(Object.keys(registrationWhyCatalogues.en ?? {}).sort());
      for (const line of Object.values(why ?? {})) expect(line.length).toBeGreaterThan(20);
    }
  });
});

describe('the language of the notice', () => {
  it('shows a language in its own words when there are some, and English otherwise, saying which', () => {
    expect(noticeLanguage('hi')).toBe('hi');
    expect(noticeLanguage('mr-IN')).toBe('mr');
    expect(noticeLanguage('ta')).toBe('en');
    expect(noticeLanguage(undefined)).toBe('en');
    expect(noticeLanguage('')).toBe('en');
  });
});

describe('normaliseWebsite', () => {
  it.each([
    ['example.org', 'https://example.org/'],
    ['  https://example.org/about  ', 'https://example.org/about'],
    ['www.example.org/menu', 'https://www.example.org/menu'],
  ])('accepts %j', (raw, href) => {
    expect(normaliseWebsite(raw)).toBe(href);
  });

  it.each([
    [''],
    ['   '],
    ['not a site'],
    ['localhost'],
    ['http://example.org'],
    ['https://user:secret@example.org'],
    ['https://example.org:8443'],
    ['javascript:alert(1)'],
    [`https://${'a'.repeat(300)}.org`],
  ])('leaves out %j, which the platform would not register', (raw) => {
    expect(normaliseWebsite(raw)).toBeNull();
  });
});

describe('buildPublicNotice', () => {
  it('builds exactly what the Business Platform records: version, digest of the words shown, language, scope and the website if given', () => {
    expect(buildPublicNotice('hi', 'example.org')).toEqual({
      noticeVersion: PUBLIC_NOTICE_VERSION,
      textDigest: noticeDigest('hi'),
      language: 'hi',
      scope: ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'],
      websiteUrl: 'https://example.org/',
    });
  });

  it('carries no website when none is given or the one given cannot be registered, and still builds the notice', () => {
    for (const raw of ['', '  ', 'not a site', 'http://example.org']) {
      const notice = buildPublicNotice('en', raw);
      expect(notice).toEqual({
        noticeVersion: PUBLIC_NOTICE_VERSION,
        textDigest: noticeDigest('en'),
        language: 'en',
        scope: ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'],
      });
      expect(Object.keys(notice)).not.toContain('websiteUrl');
    }
  });

  it('names English as the language when the owner’s own has no notice yet', () => {
    expect(buildPublicNotice('ta', '').language).toBe('en');
    expect(buildPublicNotice('ta', '').textDigest).toBe(noticeDigest('en'));
  });
});

describe('readPublicNotice, the web server’s check', () => {
  const valid = buildPublicNotice('mr', 'example.org');

  it('accepts what the page builds, whole', () => {
    expect(readPublicNotice(JSON.parse(JSON.stringify(valid)))).toEqual(valid);
  });

  it.each([
    ['not an object', 'x'],
    ['an array', []],
    ['no version', { ...valid, noticeVersion: '' }],
    ['a version with a space', { ...valid, noticeVersion: 'PN 1' }],
    ['a digest that is not sha256 hex', { ...valid, textDigest: 'sha256:abc' }],
    ['a language the platform would refuse', { ...valid, language: 'Hindi' }],
    ['no scope', { ...valid, scope: [] }],
    ['a scope it does not know', { ...valid, scope: ['OWNER_PUBLIC_PAGES', 'ANYTHING'] }],
    ['a website it would not register', { ...valid, websiteUrl: 'http://example.org' }],
  ])('refuses %s', (_name, value) => {
    expect(readPublicNotice(value)).toBeNull();
  });

  it('accepts a notice with no website', () => {
    const { websiteUrl: _left, ...without } = valid;
    expect(readPublicNotice(without)).toEqual(without);
  });
});
