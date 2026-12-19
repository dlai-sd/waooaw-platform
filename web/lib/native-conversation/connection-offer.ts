// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

// Connect by asking: when the owner asks in the conversation to connect our Google page, the invitation shows straight away.
// Two ways to know, and neither connects anything: the server's optional structured key `offerConnection: "google"` (top level of the
// latest outputs answer and in the `output.declared` event data), and the plain request in the owner's own just-sent words, read here
// in English, Hindi and Marathi only to show the card again. The owner still chooses on the card.

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

// Tolerant: absent, another provider, another type or another spelling offers nothing.
export function readOfferConnection(value: unknown): 'google' | null {
  if (!isRecord(value)) return null;
  const offer = value.offerConnection;
  return typeof offer === 'string' && offer.trim().toLowerCase() === 'google' ? 'google' : null;
}

// The turn an offer belongs to: the server's own turn id when it gives one, otherwise the declaration it came with.
export function offerTurnKey(value: unknown, fallback: string): string {
  if (isRecord(value)) {
    for (const name of ['turnId', 'executionId']) {
      const id = value[name];
      if (typeof id === 'string' && id) return id;
    }
  }
  return fallback;
}

const LATIN_CONNECT = /\b(?:connect(?:ing|ed)?|link(?:ing|ed)?)\b/i;
const LATIN_GOOGLE = /\bgoogle\b/i;
// Devanagari is compared in its decomposed form, so a dot-below letter matches however it was typed (जोड़, जोडा, जोडायचे).
const DEVANAGARI_CONNECT = ['जोड', 'कनेक्ट', 'लिंक'];
const DEVANAGARI_GOOGLE = ['गूगल', 'गुगल'];

// The plain request, only to bring the card back; a message that merely mentions Google or merely says "connect" asks nothing.
export function asksToConnectGoogle(text: string): boolean {
  if (!text) return false;
  const plain = text.normalize('NFD');
  const google = LATIN_GOOGLE.test(plain) || DEVANAGARI_GOOGLE.some((word) => plain.includes(word.normalize('NFD')));
  const connect = LATIN_CONNECT.test(plain) || DEVANAGARI_CONNECT.some((word) => plain.includes(word.normalize('NFD')));
  return google && connect;
}
