// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008)
// Constitutional basis: C-001, C-059, C-101

import type { SupportedLocale } from '@/lib/preferences';

// Beside each registration field, why it is asked. Shared-team voice, never the second person; Hindi and Marathi await review by a
// speaker (open item OI-9.1). A language without its own words shows the English.
const en = {
  displayName: 'So I know who we are, and so our work stays safe under our name.',
  businessName: 'So I can start with our own business when I read our public pages.',
  businessDomain: 'So I know what kind of business we are and which nearby businesses are like us.',
  website:
    'So I can read our site and tell us what I find. It is optional, and I ask once more before I read anything.',
  foot: 'No password to any other service is ever asked. Before I read any public page, I ask once more, in plain words.',
};
export type RegistrationWhy = typeof en;

const hi: RegistrationWhy = {
  displayName: 'ताकि मुझे पता रहे कि हम कौन हैं, और हमारा काम हमारे नाम पर सुरक्षित रहे।',
  businessName: 'ताकि हमारे सार्वजनिक पेज पढ़ते समय मैं हमारे अपने व्यवसाय से शुरू कर सकूँ।',
  businessDomain: 'ताकि मुझे पता रहे कि हम किस तरह का व्यवसाय हैं और आसपास के कौन-से व्यवसाय हमारे जैसे हैं।',
  website: 'ताकि मैं हमारी साइट पढ़कर बता सकूँ कि मुझे क्या मिला। यह वैकल्पिक है, और कुछ भी पढ़ने से पहले मैं एक बार फिर पूछता हूँ।',
  foot: 'किसी और सेवा का पासवर्ड कभी नहीं माँगा जाता। कोई भी सार्वजनिक पेज पढ़ने से पहले मैं सरल शब्दों में एक बार फिर पूछता हूँ।',
};

const mr: RegistrationWhy = {
  displayName: 'म्हणजे आम्ही कोण आहोत ते मला कळेल, आणि आमचे काम आमच्या नावाने सुरक्षित राहील.',
  businessName: 'म्हणजे आमची सार्वजनिक पाने वाचताना मी आमच्या स्वतःच्या व्यवसायापासून सुरुवात करू शकेन.',
  businessDomain: 'म्हणजे आम्ही कोणत्या प्रकारचा व्यवसाय आहोत आणि जवळचे कोणते व्यवसाय आमच्यासारखे आहेत ते मला कळेल.',
  website: 'म्हणजे मी आमची साइट वाचून मला काय सापडले ते सांगू शकेन. हे ऐच्छिक आहे, आणि काहीही वाचण्यापूर्वी मी पुन्हा एकदा विचारतो.',
  foot: 'इतर कोणत्याही सेवेचा पासवर्ड कधीही मागितला जात नाही. कोणतेही सार्वजनिक पान वाचण्यापूर्वी मी सोप्या शब्दांत पुन्हा एकदा विचारतो.',
};

export const registrationWhyCatalogues: Partial<Record<SupportedLocale, RegistrationWhy>> = { en, hi, mr };

export function registrationWhy(locale: string | undefined): RegistrationWhy {
  const language = (locale ?? 'en').slice(0, 2).toLowerCase() as SupportedLocale;
  return registrationWhyCatalogues[language] ?? en;
}
