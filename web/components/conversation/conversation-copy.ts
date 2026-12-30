// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows K-01, J-02, J-03, C-03, G-16, G-20, S-08
// Constitutional basis: C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R005
// Constitutional basis: C-059, C-063, C-101
// The words the conversation dock and the Guide add around the messages, in English, Hindi and Marathi. A customer never
// reads an internal code here: a reason code is turned into a plain sentence by `unavailableText` and nothing else.

import { resolveLocale } from '@/lib/preferences';

export interface ConversationCopy {
  enterHint: string;
  optionsLabel: string;
  chooseSkillHint: string;
  pointingTag: string;
  stopPointing: string;
  pinPointing: string;
  pointingPlaceholder: string;
  quickLabel: string;
  quickYes: string;
  quickNo: string;
  reference: string;
  retryIn: string;
  editAndSend: string;
  sendFailed: string;
  sendRefused: string;
  tryAgain: string;
  details: string;
  markSent: string;
  markWaiting: string;
  markFailed: string;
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
  pinPointing: 'Keep pointing at {label} for my next messages',
  pointingPlaceholder: 'Tell me about {label}, or press Esc to let it go',
  quickLabel: 'Quick answers',
  quickYes: 'Yes, that is right',
  quickNo: 'Not ours',
  reference: 'Reference: {id}',
  retryIn: 'You can try again in {n} seconds.',
  editAndSend: 'Edit and send again',
  sendFailed: 'That did not go through. Nothing was lost. Try again.',
  sendRefused: 'That could not be sent as it is. Nothing was lost. Edit it and send it again.',
  tryAgain: 'Try again',
  details: 'Details',
  markSent: 'Sent',
  markWaiting: 'Waiting to send',
  markFailed: 'Not sent',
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
  pinPointing: 'मेरे अगले संदेशों के लिए {label} पर ध्यान बनाए रखें',
  pointingPlaceholder: '{label} के बारे में बताइए, या छोड़ने के लिए Esc दबाइए',
  quickLabel: 'जल्दी जवाब',
  quickYes: 'हाँ, यह सही है',
  quickNo: 'यह हमारा नहीं है',
  reference: 'संदर्भ: {id}',
  retryIn: '{n} सेकंड बाद आप फिर कोशिश कर सकते हैं।',
  editAndSend: 'बदलें और फिर भेजें',
  sendFailed: 'यह नहीं जा सका। कुछ भी खोया नहीं है। फिर कोशिश करें।',
  sendRefused: 'यह जैसा है वैसा नहीं भेजा जा सकता। कुछ भी खोया नहीं है। इसे बदलकर फिर भेजें।',
  tryAgain: 'फिर कोशिश करें',
  details: 'ब्योरा',
  markSent: 'भेजा गया',
  markWaiting: 'भेजने की प्रतीक्षा में',
  markFailed: 'नहीं भेजा गया',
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
  pinPointing: 'माझ्या पुढील संदेशांसाठी {label} वर लक्ष ठेवा',
  pointingPlaceholder: '{label} बद्दल सांगा, किंवा सोडण्यासाठी Esc दाबा',
  quickLabel: 'झटपट उत्तरे',
  quickYes: 'हो, हे बरोबर आहे',
  quickNo: 'हे आमचे नाही',
  reference: 'संदर्भ: {id}',
  retryIn: '{n} सेकंदांनी तुम्ही पुन्हा प्रयत्न करू शकता.',
  editAndSend: 'बदला आणि पुन्हा पाठवा',
  sendFailed: 'ते गेले नाही. काहीही गमावलेले नाही. पुन्हा प्रयत्न करा.',
  sendRefused: 'हे जसे आहे तसे पाठवता येत नाही. काहीही गमावलेले नाही. ते बदलून पुन्हा पाठवा.',
  tryAgain: 'पुन्हा प्रयत्न करा',
  details: 'तपशील',
  markSent: 'पाठवले',
  markWaiting: 'पाठवण्याच्या प्रतीक्षेत',
  markFailed: 'पाठवले नाही',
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
