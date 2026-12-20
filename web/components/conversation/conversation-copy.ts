// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows K-01, J-02, J-03, C-03, G-16, G-20, S-08
// Constitutional basis: C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)
// The words the conversation dock and the Guide add around the messages, in English, Hindi and Marathi. A customer never
// reads an internal code here: a reason code is turned into a plain sentence by `unavailableText` and nothing else.

import { resolveLocale } from '@/lib/preferences';

export interface ConversationCopy {
  enterHint: string;
  optionsLabel: string;
  chooseSkillHint: string;
  pointingTag: string;
  stopPointing: string;
  pointingPlaceholder: string;
  quickLabel: string;
  quickYes: string;
  quickNo: string;
  reference: string;
  retryIn: string;
  editAndSend: string;
  checkNotYet: string;
  checkNotReached: string;
  checkArrived: string;
  checkFailed: string;
  stopped: string;
  stoppedOwner: string;
  stoppedSupport: string;
  noSkills: string;
  trialEnded: string;
  cannotTake: string;
  sameAsBefore: string;
}

const en: ConversationCopy = {
  enterHint: 'Enter to send, Shift+Enter for a new line',
  optionsLabel: 'Options for this message',
  chooseSkillHint: 'Choose a skill in the options menu to send.',
  pointingTag: 'Pointing at: {label}',
  stopPointing: 'Stop pointing at {label}',
  pointingPlaceholder: 'Tell me about {label}, or press Esc to let it go',
  quickLabel: 'Quick answers',
  quickYes: 'Yes, that is right',
  quickNo: 'Not ours',
  reference: 'Reference: {id}',
  retryIn: 'You can try again in {n} seconds.',
  editAndSend: 'Edit and send again',
  checkNotYet: 'We have not received a reply yet.',
  checkNotReached: 'It did not reach me, please send it again.',
  checkArrived: 'The reply has arrived.',
  checkFailed: 'We could not check just now. Please try again.',
  stopped: 'Work is stopped. Nothing runs until you restart it.',
  stoppedOwner: 'The owner of this account can restart it.',
  stoppedSupport: 'Please contact support.',
  noSkills: 'No skills are switched on for this professional yet.',
  trialEnded: 'Your trial has ended, so messages are closed.',
  cannotTake: 'This professional cannot take messages in your Trial yet.',
  sameAsBefore: 'Same as before. Tell me more about what you want to know.',
};

const hi: ConversationCopy = {
  enterHint: 'भेजने के लिए Enter, नई पंक्ति के लिए Shift+Enter',
  optionsLabel: 'इस संदेश के विकल्प',
  chooseSkillHint: 'भेजने के लिए विकल्प मेनू से कोई स्किल चुनें।',
  pointingTag: 'चुना हुआ: {label}',
  stopPointing: '{label} से ध्यान हटाएँ',
  pointingPlaceholder: '{label} के बारे में बताइए, या छोड़ने के लिए Esc दबाइए',
  quickLabel: 'जल्दी जवाब',
  quickYes: 'हाँ, यह सही है',
  quickNo: 'यह हमारा नहीं है',
  reference: 'संदर्भ: {id}',
  retryIn: '{n} सेकंड बाद आप फिर कोशिश कर सकते हैं।',
  editAndSend: 'बदलें और फिर भेजें',
  checkNotYet: 'अभी तक जवाब नहीं मिला है।',
  checkNotReached: 'यह मुझ तक नहीं पहुँचा, कृपया फिर से भेजें।',
  checkArrived: 'जवाब आ गया है।',
  checkFailed: 'अभी जाँच नहीं हो सकी। कृपया फिर कोशिश करें।',
  stopped: 'काम रुका हुआ है। जब तक आप इसे फिर शुरू नहीं करते, कुछ नहीं चलेगा।',
  stoppedOwner: 'इस खाते के मालिक इसे फिर शुरू कर सकते हैं।',
  stoppedSupport: 'कृपया सहायता से संपर्क करें।',
  noSkills: 'इस प्रोफ़ेशनल के लिए अभी कोई स्किल चालू नहीं है।',
  trialEnded: 'आपका ट्रायल पूरा हो गया है, इसलिए संदेश बंद हैं।',
  cannotTake: 'यह प्रोफ़ेशनल अभी आपके ट्रायल में संदेश नहीं ले सकता।',
  sameAsBefore: 'पहले जैसा ही है। आप क्या जानना चाहते हैं, थोड़ा और बताइए।',
};

const mr: ConversationCopy = {
  enterHint: 'पाठवण्यासाठी Enter, नवीन ओळीसाठी Shift+Enter',
  optionsLabel: 'या संदेशाचे पर्याय',
  chooseSkillHint: 'पाठवण्यासाठी पर्याय मेनूमधून एखादे स्किल निवडा.',
  pointingTag: 'निवडलेले: {label}',
  stopPointing: '{label} वरून लक्ष काढा',
  pointingPlaceholder: '{label} बद्दल सांगा, किंवा सोडण्यासाठी Esc दाबा',
  quickLabel: 'झटपट उत्तरे',
  quickYes: 'हो, हे बरोबर आहे',
  quickNo: 'हे आमचे नाही',
  reference: 'संदर्भ: {id}',
  retryIn: '{n} सेकंदांनी तुम्ही पुन्हा प्रयत्न करू शकता.',
  editAndSend: 'बदला आणि पुन्हा पाठवा',
  checkNotYet: 'अजून उत्तर मिळालेले नाही.',
  checkNotReached: 'हे माझ्यापर्यंत पोहोचले नाही, कृपया पुन्हा पाठवा.',
  checkArrived: 'उत्तर आले आहे.',
  checkFailed: 'आत्ता तपासता आले नाही. कृपया पुन्हा प्रयत्न करा.',
  stopped: 'काम थांबले आहे. तुम्ही ते पुन्हा सुरू करेपर्यंत काहीही चालणार नाही.',
  stoppedOwner: 'या खात्याचे मालक ते पुन्हा सुरू करू शकतात.',
  stoppedSupport: 'कृपया सहाय्याशी संपर्क साधा.',
  noSkills: 'या प्रोफेशनलसाठी अजून कोणतेही स्किल सुरू नाही.',
  trialEnded: 'तुमचा ट्रायल संपला आहे, म्हणून संदेश बंद आहेत.',
  cannotTake: 'हा प्रोफेशनल अजून तुमच्या ट्रायलमध्ये संदेश घेऊ शकत नाही.',
  sameAsBefore: 'आधीसारखेच आहे. तुम्हाला काय जाणून घ्यायचे आहे, ते थोडे अधिक सांगा.',
};

export const conversationCatalogues = { en, hi, mr } as const;

/** Hindi and Marathi have their own words; every other language the portal offers reads English here. */
export function conversationCopy(locale: string | undefined): ConversationCopy {
  const language = resolveLocale(locale);
  return language === 'hi' ? hi : language === 'mr' ? mr : en;
}

/** Fills {name}-style placeholders; a value that is not given stays as written so a mistake is visible, never blank. */
export function fillCopy(template: string, values: Record<string, string | number> = {}): string {
  return template.replace(/\{(\w+)\}/g, (whole, key: string) => (key in values ? String(values[key]) : whole));
}

/** The sentence the composer shows when it cannot take a message, from the reason the platform gave. */
export function unavailableText(copy: ConversationCopy, reason: string | undefined): string {
  const code = (reason ?? '').toUpperCase();
  if (code.includes('STOP')) return copy.stopped;
  if (code === 'NO_ACCEPTED_SKILL') return copy.noSkills;
  if (code.includes('EXPIRED') || code.includes('ENDED')) return copy.trialEnded;
  return copy.cannotTake;
}

/** Who can restart stopped work, in words. Unknown stays neutral. */
export function restartText(copy: ConversationCopy, restartBy: 'owner' | 'support' | undefined): string {
  return restartBy === 'owner' ? copy.stoppedOwner : copy.stoppedSupport;
}
