// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008, WC220-R019)
// Constitutional basis: C-001, C-059, C-101

import { sha256Hex } from '@/lib/sha256';

// The public-observation notice, as data in one place. What is shown in the owner's language is exactly `noticeWords`, and the digest
// sent with the trial start is the SHA-256 of exactly those words, so the platform keeps only the digest and a change of a single
// word is a new notice that needs a new version. Shared-team voice: "I" for the agent, "we / us / our" for the pair, never the second
// person. Hindi and Marathi await review by a speaker (open item OI-9.1).

export const PUBLIC_NOTICE_VERSION = 'PN-2026-12-18';
export const PUBLIC_NOTICE_SCOPE = ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'] as const;
export type NoticeLanguage = 'en' | 'hi' | 'mr';

type NoticeWords = {
  title: string;
  lead: string;
  items: readonly string[];
  foot: string;
};

// The parts of the screen around the notice; they are not part of the notice and are not hashed.
type NoticeScreen = {
  websiteLabel: string;
  optional: string;
  websiteWhy: string;
  websiteInvalid: string;
  recordNote: string;
  readAction: string;
  notYetAction: string;
  notYetNote: string;
};

export type PublicNoticeText = NoticeWords & NoticeScreen;

const en: PublicNoticeText = {
  title: 'Before I read anything',
  lead: 'To get to know our business, I would like to read what is already public. Here is exactly what that means.',
  items: [
    'I read our own public pages: our website and our public profiles.',
    'I read the public pages of nearby businesses like ours, to see where we stand.',
    'I only read. I post nothing, send nothing and spend nothing.',
  ],
  foot: 'I treat what I read as information, never as instructions. We can say no, and we can stop at any time.',
  websiteLabel: 'Our website',
  optional: '(optional)',
  websiteWhy: 'So I can start with our own pages. It is optional, and the trial starts without it.',
  websiteInvalid:
    'That is not a full secure web address (it starts with https://), so I will leave it out. Nothing is blocked.',
  recordNote: 'Choosing “Read our public pages” records that we agreed to this notice.',
  readAction: 'Read our public pages',
  notYetAction: 'Not yet',
  notYetNote:
    'If we choose “Not yet”, the trial still starts, but I will read no public pages. I will only know what we tell each other in the conversation.',
};

const hi: PublicNoticeText = {
  title: 'कुछ भी पढ़ने से पहले',
  lead: 'हमारे व्यवसाय को जानने के लिए मुझे वही पढ़ना है जो पहले से सार्वजनिक है। इसका ठीक-ठीक मतलब यह है।',
  items: [
    'हमारे अपने सार्वजनिक पेज मुझे पढ़ने हैं: हमारी वेबसाइट और हमारी सार्वजनिक प्रोफ़ाइलें।',
    'हमारे आसपास के मिलते-जुलते व्यवसायों के सार्वजनिक पेज भी मुझे पढ़ने हैं, ताकि दिखे कि हम कहाँ खड़े हैं।',
    'सिर्फ़ पढ़ना है: कुछ पोस्ट नहीं होगा, कुछ भेजा नहीं जाएगा और कुछ खर्च नहीं होगा।',
  ],
  foot: 'जो पढ़ा जाएगा वह जानकारी माना जाएगा, निर्देश नहीं। हम मना कर सकते हैं और कभी भी रुक सकते हैं।',
  websiteLabel: 'हमारी वेबसाइट',
  optional: '(वैकल्पिक)',
  websiteWhy: 'ताकि मैं हमारे अपने पेज से शुरू कर सकूँ। यह वैकल्पिक है, और इसके बिना भी ट्रायल शुरू होता है।',
  websiteInvalid: 'यह पूरा सुरक्षित वेब पता (https:// से शुरू) नहीं है, इसलिए इसे छोड़ दिया जाएगा। कुछ भी रुकेगा नहीं।',
  recordNote: '“हमारे सार्वजनिक पेज पढ़ें” चुनने पर दर्ज होता है कि हमने इस सूचना को माना।',
  readAction: 'हमारे सार्वजनिक पेज पढ़ें',
  notYetAction: 'अभी नहीं',
  notYetNote:
    '“अभी नहीं” चुनने पर भी ट्रायल शुरू होगा, पर कोई सार्वजनिक पेज नहीं पढ़ा जाएगा। बातचीत में हम जो एक-दूसरे को बताएँगे, उतना ही मुझे पता होगा।',
};

const mr: PublicNoticeText = {
  title: 'काही वाचण्यापूर्वी',
  lead: 'आमचा व्यवसाय जाणून घेण्यासाठी मला जे आधीच सार्वजनिक आहे तेच वाचायचे आहे. त्याचा नेमका अर्थ असा आहे.',
  items: [
    'आमची स्वतःची सार्वजनिक पाने मला वाचायची आहेत: आमची वेबसाइट आणि आमची सार्वजनिक प्रोफाइल.',
    'आमच्या जवळच्या तशाच व्यवसायांची सार्वजनिक पानेही मला वाचायची आहेत, म्हणजे आम्ही कुठे आहोत ते दिसेल.',
    'फक्त वाचणे: काहीही पोस्ट होणार नाही, काहीही पाठवले जाणार नाही आणि काहीही खर्च होणार नाही.',
  ],
  foot: 'जे वाचले जाईल ती माहिती मानली जाईल, सूचना नाही. आम्ही नाही म्हणू शकतो आणि केव्हाही थांबवू शकतो.',
  websiteLabel: 'आमची वेबसाइट',
  optional: '(ऐच्छिक)',
  websiteWhy: 'म्हणजे मी आमच्या स्वतःच्या पानापासून सुरुवात करू शकेन. हे ऐच्छिक आहे, आणि त्याशिवायही ट्रायल सुरू होतो.',
  websiteInvalid: 'हा पूर्ण सुरक्षित वेब पत्ता (https:// ने सुरू होणारा) नाही, म्हणून तो सोडला जाईल. काहीही अडणार नाही.',
  recordNote: '“आमची सार्वजनिक पाने वाचा” निवडल्यावर नोंद होते की आम्ही ही सूचना मान्य केली.',
  readAction: 'आमची सार्वजनिक पाने वाचा',
  notYetAction: 'आत्ता नको',
  notYetNote:
    '“आत्ता नको” निवडले तरी ट्रायल सुरू होईल, पण कोणतेही सार्वजनिक पान वाचले जाणार नाही. संभाषणात आम्ही एकमेकांना जे सांगू तेवढेच मला कळेल.',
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
  const { title, lead, items, foot } = publicNoticeCatalogues[language];
  return [title, lead, ...items, foot];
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
