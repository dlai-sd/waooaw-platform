// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008, WC220-R019)
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003
// Constitutional basis: C-059, C-063, C-101

import { sha256Hex } from '@/lib/sha256';

// The public-observation notice, as data in one place. It is the second part of the trial and hire "I agree to terms" checkbox: what
// is shown beside the box in the owner's language is exactly `noticeWords`, and the digest sent with the trial start is the SHA-256
// of exactly those words, so the platform keeps only the digest and a change of a single word is a new notice that needs a new
// version. Hindi and Marathi are written with the model and ship without a human gate (Founder decision D5).

export const PUBLIC_NOTICE_VERSION = 'PN-2026-12-20';
export const PUBLIC_NOTICE_SCOPE = ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'] as const;
export type NoticeLanguage = 'en' | 'hi' | 'mr';

type NoticeWords = {
  lead: string;
  items: readonly string[];
  foot: string;
};

// The terms sentence of the same checkbox, around its two links; it is not part of the notice and is not hashed.
type TermsSentence = {
  beforeTrial: string;
  betweenTrial: string;
  beforeHire: string;
  betweenHire: string;
  contract: string;
  privacy: string;
  end: string;
};

// The words around the website field of the sign-up form; they are not part of the notice and are not hashed.
type NoticeScreen = {
  websiteLabel: string;
  optional: string;
};

export type PublicNoticeText = NoticeWords & NoticeScreen & { terms: TermsSentence };

const en: PublicNoticeText = {
  lead: 'I also agree that the agent reads what is already public about my business.',
  items: [
    'It reads my website, my public profiles and the public pages of nearby businesses like mine.',
    'It only reads: it posts nothing, sends nothing and spends nothing.',
  ],
  foot: 'It treats what it reads as information, never as instructions.',
  websiteLabel: 'Our website',
  optional: '(optional)',
  terms: {
    beforeTrial: 'I have opened and accept the',
    betweenTrial: 'for this Trial and acknowledge the',
    beforeHire: 'I have opened and accept the',
    betweenHire: 'for this Hire and acknowledge the',
    contract: 'Employment Contract',
    privacy: 'Privacy Policy',
    end: '.',
  },
};

const hi: PublicNoticeText = {
  lead: 'साथ ही यह भी स्वीकार है कि एजेंट मेरे व्यवसाय के बारे में वही पढ़ेगा जो पहले से सार्वजनिक है।',
  items: [
    'वह मेरी वेबसाइट, मेरी सार्वजनिक प्रोफ़ाइलें और मेरे जैसे आसपास के व्यवसायों के सार्वजनिक पेज पढ़ेगा।',
    'वह सिर्फ़ पढ़ेगा: कुछ पोस्ट नहीं करेगा, कुछ भेजेगा नहीं और कुछ खर्च नहीं करेगा।',
  ],
  foot: 'वह जो पढ़ेगा उसे जानकारी माना जाएगा, निर्देश नहीं।',
  websiteLabel: 'हमारी वेबसाइट',
  optional: '(वैकल्पिक)',
  terms: {
    beforeTrial: 'इस ट्रायल का',
    betweenTrial: 'मैंने खोलकर देखा और स्वीकार किया है, तथा',
    beforeHire: 'इस नियुक्ति का',
    betweenHire: 'मैंने खोलकर देखा और स्वीकार किया है, तथा',
    contract: 'रोज़गार अनुबंध',
    privacy: 'गोपनीयता नीति',
    end: ' देखी है।',
  },
};

const mr: PublicNoticeText = {
  lead: 'तसेच हेही मान्य आहे की एजंट माझ्या व्यवसायाबद्दल जे आधीच सार्वजनिक आहे तेच वाचेल.',
  items: [
    'तो माझी वेबसाइट, माझी सार्वजनिक प्रोफाइल आणि माझ्यासारख्या जवळच्या व्यवसायांची सार्वजनिक पाने वाचेल.',
    'तो फक्त वाचेल: काहीही पोस्ट करणार नाही, काहीही पाठवणार नाही आणि काहीही खर्च करणार नाही.',
  ],
  foot: 'तो जे वाचेल ती माहिती मानली जाईल, सूचना नाही.',
  websiteLabel: 'आमची वेबसाइट',
  optional: '(ऐच्छिक)',
  terms: {
    beforeTrial: 'या ट्रायलचा',
    betweenTrial: 'मी उघडून पाहिला आणि स्वीकारला आहे, तसेच',
    beforeHire: 'या नियुक्तीचा',
    betweenHire: 'मी उघडून पाहिला आणि स्वीकारला आहे, तसेच',
    contract: 'रोजगार करार',
    privacy: 'गोपनीयता धोरण',
    end: ' पाहिले आहे.',
  },
};

export const publicNoticeCatalogues: Record<NoticeLanguage, PublicNoticeText> = { en, hi, mr };

// A language without a notice in its own words is shown in English, and the language sent says so.
export function noticeLanguage(locale: string | undefined): NoticeLanguage {
  const language = (locale ?? 'en').slice(0, 2).toLowerCase();
  return language === 'hi' || language === 'mr' ? language : 'en';
}

export const publicNoticeText = (language: NoticeLanguage): PublicNoticeText => publicNoticeCatalogues[language];

// The words the owner reads, in the order they are shown.
export function noticeWords(language: NoticeLanguage): string[] {
  const { lead, items, foot } = publicNoticeCatalogues[language];
  return [lead, ...items, foot];
}

export const noticeDigest = (language: NoticeLanguage): string =>
  `sha256:${sha256Hex(noticeWords(language).join('\n'))}`;

// The platform registers only a secure address with a host, no credentials, no space and the default port.
export function normaliseWebsite(raw: string): string | null {
  const value = raw.trim();
  if (!value || value.length > 300 || /\s/.test(value)) return null;
  const candidate = /^[a-z][a-z0-9+.-]*:\/\//i.test(value) ? value : `https://${value}`;
  let url: URL;
  try {
    url = new URL(candidate);
  } catch {
    return null;
  }
  const valid = url.protocol === 'https:' && url.hostname.includes('.') && !url.username && !url.password && !url.port;
  return valid ? url.href : null;
}

// What goes to the platform with the trial start (the Business Platform's TrialPublicNotice).
export type PublicNoticePayload = {
  noticeVersion: string;
  textDigest: string;
  language: NoticeLanguage;
  scope: string[];
  websiteUrl?: string;
};

export function buildPublicNotice(locale: string | undefined, website: string): PublicNoticePayload {
  const language = noticeLanguage(locale);
  const websiteUrl = normaliseWebsite(website);
  return {
    noticeVersion: PUBLIC_NOTICE_VERSION,
    textDigest: noticeDigest(language),
    language,
    scope: [...PUBLIC_NOTICE_SCOPE],
    ...(websiteUrl ? { websiteUrl } : {}),
  };
}

const versionPattern = /^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$/;
const digestPattern = /^sha256:[0-9a-f]{64}$/;
const languagePattern = /^[a-z]{2,3}(-[A-Z]{2})?$/;

// The web server's check of what the browser sent, the same shapes the Business Platform checks. Null when it is not a notice.
export function readPublicNotice(value: unknown): PublicNoticePayload | null {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return null;
  const raw = value as Record<string, unknown>;
  const scope = Array.isArray(raw.scope) ? raw.scope : [];
  const website =
    raw.websiteUrl === undefined
      ? undefined
      : normaliseWebsite(typeof raw.websiteUrl === 'string' ? raw.websiteUrl : '');
  if (
    typeof raw.noticeVersion !== 'string' ||
    !versionPattern.test(raw.noticeVersion) ||
    typeof raw.textDigest !== 'string' ||
    !digestPattern.test(raw.textDigest) ||
    typeof raw.language !== 'string' ||
    !languagePattern.test(raw.language) ||
    scope.length === 0 ||
    !scope.every((item) => (PUBLIC_NOTICE_SCOPE as readonly string[]).includes(item as string)) ||
    website === null
  )
    return null;
  return {
    noticeVersion: raw.noticeVersion,
    textDigest: raw.textDigest,
    language: raw.language as NoticeLanguage,
    scope: [...new Set(scope as string[])],
    ...(website ? { websiteUrl: website } : {}),
  };
}
