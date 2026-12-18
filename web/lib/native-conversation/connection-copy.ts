// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101
// The words of the invitation to connect our Google page and of the read status of each source. Shared-team voice: "I" for the agent,
// "we / us / our" for the pair, the second person never. Connecting is offered and never required: every line says plainly what I can
// and cannot see. Hindi and Marathi await review by a speaker (open item OI-9.1).

import type { SupportedLocale } from '@/lib/preferences';

const en = {
  googleRegionLabel: 'Connect our Google page, if we want to',
  googleInviteTitle: 'Connect our Google page',
  googleInviteSee:
    'What I will see: our own Google page, with its reviews and our replies, the calls, the direction requests and our posts. I only read. I post nothing and spend nothing, and we can disconnect any time.',
  googleInviteWhy: 'Connecting is our choice. Without it I only see what is public, and everything still works.',
  googleConnect: 'Connect our Google page',
  googleConnecting: 'Opening Google…',
  googleNotNow: 'Not now',
  googleQuietLink: 'Connect our Google page',
  googleOnlyPublic: 'I only see what is public.',
  googleConnectedTitle: 'Our Google page: connected, read-only',
  googleConnectedLine: 'I can see our page now.',
  googleManage: 'See or disconnect',
  googleUnavailable: 'Connecting is not switched on yet, so I carry on with what is public.',
  googleFailed: 'We could not connect just now. Nothing changed, and I carry on with what is public.',
  googleNeedsRepair: 'Our Google connection needs to be reconnected. Until then I only see what is public.',
  pieceConnected: 'Connected, read-only',
  seeTitle: 'What I can see now',
  sourcesLabel: 'What I can see now, source by source',
  sourceRead: 'read',
  sourceConnected: 'connected',
  sourceBlocked: 'I could not read that page',
  sourceNotRead: 'not read yet',
  sourceReading: 'reading…',
  sourceLine: '{label}: {state}',
  sourceAsOf: 'as of {date}',
};

export type ConnectionCopy = typeof en;

const hi: ConnectionCopy = {
  googleRegionLabel: 'चाहें तो हमारा Google पेज जोड़ें',
  googleInviteTitle: 'हमारा Google पेज जोड़ें',
  googleInviteSee:
    'मुझे क्या दिखेगा: हमारा अपना Google पेज, उसकी समीक्षाएँ और हमारे जवाब, कॉल, रास्ता पूछने के अनुरोध और हमारी पोस्ट। सिर्फ़ पढ़ना है: कुछ पोस्ट नहीं होगा, कुछ खर्च नहीं होगा, और हम कभी भी हटा सकते हैं।',
  googleInviteWhy: 'जोड़ना हमारी मर्ज़ी है। न जोड़ें तो मुझे सिर्फ़ वही दिखता है जो सार्वजनिक है, और सब कुछ फिर भी चलता है।',
  googleConnect: 'हमारा Google पेज जोड़ें',
  googleConnecting: 'Google खुल रहा है…',
  googleNotNow: 'अभी नहीं',
  googleQuietLink: 'हमारा Google पेज जोड़ें',
  googleOnlyPublic: 'मुझे सिर्फ़ वही दिखता है जो सार्वजनिक है।',
  googleConnectedTitle: 'हमारा Google पेज: जुड़ा है, सिर्फ़ पढ़ने के लिए',
  googleConnectedLine: 'अब मुझे हमारा पेज दिख रहा है।',
  googleManage: 'देखें या हटाएँ',
  googleUnavailable: 'जोड़ना अभी चालू नहीं है, इसलिए जो सार्वजनिक है उसी से काम आगे बढ़ेगा।',
  googleFailed: 'अभी जोड़ नहीं पाए। कुछ नहीं बदला, और जो सार्वजनिक है उसी से काम आगे बढ़ेगा।',
  googleNeedsRepair: 'हमारा Google कनेक्शन दोबारा जोड़ना होगा। तब तक मुझे सिर्फ़ वही दिखता है जो सार्वजनिक है।',
  pieceConnected: 'जुड़ा है, सिर्फ़ पढ़ने के लिए',
  seeTitle: 'अभी मुझे क्या दिखता है',
  sourcesLabel: 'अभी मुझे क्या दिखता है, स्रोत के अनुसार',
  sourceRead: 'पढ़ लिया',
  sourceConnected: 'जुड़ा है',
  sourceBlocked: 'वह पेज पढ़ा नहीं जा सका',
  sourceNotRead: 'अभी पढ़ा नहीं',
  sourceReading: 'पढ़ा जा रहा है…',
  sourceLine: '{label}: {state}',
  sourceAsOf: '{date} तक',
};

const mr: ConnectionCopy = {
  googleRegionLabel: 'हवे असल्यास आमचे Google पान जोडा',
  googleInviteTitle: 'आमचे Google पान जोडा',
  googleInviteSee:
    'मला काय दिसेल: आमचे स्वतःचे Google पान, त्यावरची परीक्षणे आणि आमची उत्तरे, कॉल, दिशा विचारण्याच्या विनंत्या आणि आमच्या पोस्ट. फक्त वाचणे: काहीही पोस्ट होणार नाही, काहीही खर्च होणार नाही आणि आम्ही केव्हाही तोडू शकतो.',
  googleInviteWhy: 'जोडणे आमची निवड आहे. न जोडल्यास मला फक्त जे सार्वजनिक आहे तेच दिसते, आणि सर्व काही तरीही चालते.',
  googleConnect: 'आमचे Google पान जोडा',
  googleConnecting: 'Google उघडत आहे…',
  googleNotNow: 'आत्ता नको',
  googleQuietLink: 'आमचे Google पान जोडा',
  googleOnlyPublic: 'मला फक्त जे सार्वजनिक आहे तेच दिसते.',
  googleConnectedTitle: 'आमचे Google पान: जोडले आहे, फक्त वाचण्यासाठी',
  googleConnectedLine: 'आता मला आमचे पान दिसत आहे.',
  googleManage: 'पहा किंवा तोडा',
  googleUnavailable: 'जोडणी अजून सुरू झालेली नाही, म्हणून जे सार्वजनिक आहे त्यावरच काम पुढे जाईल.',
  googleFailed: 'आत्ता जोडता आले नाही. काही बदलले नाही, आणि जे सार्वजनिक आहे त्यावरच काम पुढे जाईल.',
  googleNeedsRepair: 'आमचे Google कनेक्शन पुन्हा जोडावे लागेल. तोपर्यंत मला फक्त जे सार्वजनिक आहे तेच दिसते.',
  pieceConnected: 'जोडले आहे, फक्त वाचण्यासाठी',
  seeTitle: 'आता मला काय दिसते',
  sourcesLabel: 'आता मला काय दिसते, स्रोतानुसार',
  sourceRead: 'वाचले',
  sourceConnected: 'जोडले आहे',
  sourceBlocked: 'ते पान वाचता आले नाही',
  sourceNotRead: 'अजून वाचले नाही',
  sourceReading: 'वाचत आहे…',
  sourceLine: '{label}: {state}',
  sourceAsOf: '{date} पर्यंत',
};

export const connectionCopyCatalogues: Partial<Record<SupportedLocale, ConnectionCopy>> = { en, hi, mr };

export function connectionCopy(locale: string | undefined): ConnectionCopy {
  const language = (locale ?? 'en').slice(0, 2).toLowerCase() as SupportedLocale;
  return connectionCopyCatalogues[language] ?? en;
}
