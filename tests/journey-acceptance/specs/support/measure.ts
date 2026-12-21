// Implements: work-contracts/WC-221-ai-native-trial-recovery.md H-01 (one step for each fixed row of WC-221)
// Constitutional basis: C-059 (Implementation Traceability), C-049 (Honest Limitation)
// Pure helpers the WC-221 steps share: the characters that broke a send, colour reading, word counts and the internal-code pattern.
// Nothing here touches a browser, so the unit tests can run it without Playwright.

/** One message for each character class that made the platform refuse a send (C-01, C-02): a short pause separates them. */
export const SPECIAL_MESSAGES: readonly string[] = [
  "C++ and 20+ ladies",
  "50% off & more",
  'Our studio is called "Bridal Glow"',
  "It's a ladies' salon",
  "price is < 500 and not > 5000",
  "one\ttwo\tthree",
  "बहुत अच्छा सैलून",
  "आमचे सलून पुण्यात आहे",
  "We love it 💄✨",
];

/** A line of a customer page that is an internal code (NO_ACCEPTED_SKILL, STOPPED_EMERGENCY): capitals and underscores, at least two words. */
export const INTERNAL_CODE = /[A-Z]{3,}_[A-Z_]{3,}/u;

/** What a customer reads when a send failed: any of these on screen after a send means it did not work. */
export const SEND_FAILURE_TEXT = /unavailable|send outcome unresolved|professional processing failed|must be reconciled|that did not go through|यह नहीं जा सका|ते गेले नाही/iu;

export const DEVANAGARI = /[\u0900-\u097F]/u;

export interface LineShare {
  lines: number;
  /** Lines that carry Devanagari, or that are brand or proper nouns, or hold no word of three letters (numbers, symbols). */
  translated: number;
  percent: number;
}

/** Brand and product names are not translated: a line made only of these words counts as translated. */
const BRAND_WORDS = new Set(["waooaw", "whatsapp", "instagram", "facebook", "youtube", "google", "linkedin", "razorpay", "digital", "marketing", "ai", "dma"]);

/** The share of visible lines (longer than three characters) that read in Devanagari, or are brand words, numbers or symbols only. */
export function devanagariShare(text: string): LineShare {
  const lines = text
    .split(/\n+/u)
    .map((line) => line.trim())
    .filter((line) => line.length > 3);
  const translated = lines.filter((line) => {
    if (DEVANAGARI.test(line)) {
      return true;
    }
    const words = line.toLowerCase().match(/[a-z]{3,}/gu) ?? [];
    return words.every((word) => BRAND_WORDS.has(word));
  }).length;
  return { lines: lines.length, translated, percent: lines.length === 0 ? 100 : Math.round((100 * translated) / lines.length) };
}

/** The hue (0 to 360) of a computed CSS colour in the forms a browser reports (rgb, rgba, color(srgb ...)); undefined when it cannot be read. */
export function hueOf(colour: string): number | undefined {
  const channels = readChannels(colour);
  if (channels === undefined) {
    return undefined;
  }
  const [red, green, blue] = channels;
  const high = Math.max(red, green, blue);
  const low = Math.min(red, green, blue);
  const spread = high - low;
  if (spread < 0.02) {
    return undefined;
  }
  let hue: number;
  if (high === red) {
    hue = ((green - blue) / spread) % 6;
  } else if (high === green) {
    hue = (blue - red) / spread + 2;
  } else {
    hue = (red - green) / spread + 4;
  }
  return Math.round(((hue * 60) + 360) % 360);
}

function readChannels(colour: string): [number, number, number] | undefined {
  const numbers = (colour.match(/-?\d*\.?\d+(?:e-?\d+)?/giu) ?? []).map(Number);
  if (/^color\(\s*srgb/iu.test(colour) && numbers.length >= 3) {
    return [numbers[0], numbers[1], numbers[2]];
  }
  if (/^rgba?\(/iu.test(colour) && numbers.length >= 3) {
    return [numbers[0] / 255, numbers[1] / 255, numbers[2] / 255];
  }
  return undefined;
}

/** Light orange (the "review me" tile) sits between red-orange and yellow. */
export const isWarm = (hue: number | undefined): boolean => hue !== undefined && hue >= 10 && hue <= 60;

/** Green (the confirmed tile). */
export const isGreen = (hue: number | undefined): boolean => hue !== undefined && hue >= 80 && hue <= 170;

/** Descriptions in the application's top frame are at most this long (WC-221 S-07). */
export const DESCRIPTION_LIMIT = 60;
