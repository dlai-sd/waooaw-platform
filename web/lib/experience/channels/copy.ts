// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S14 (ADD-23, ADD-24, M06-A07, M06-A13)
// Constitutional basis: C-023, C-059, C-063

// Chrome copy for the handoff surface. English only; other locales fall back and say so (`translated: false`).
// Plain business language: no skill, token or channel jargon.
const english = {
  handoffRegion: 'Opened from WhatsApp',
  handoffOpen: 'This is the same piece of work you were looking at in WhatsApp.',
  handoffStale: 'This piece of work has changed since the message was sent. Showing the current one instead.',
  handoffSuperseded: 'This was replaced by a newer version. Open the newer version to continue.',
  handoffForeign: 'This link is not for your account, so nothing is shown.',
  handoffSignedOut: 'Sign in to see this piece of work.',
  handoffRecover: 'Go to your professional',
  handoffRedemptionUnavailable: 'Opening a WhatsApp link here is not available yet. Sign in to find this work.',
  draftNotCarried:
    'A message you have not sent stays where you typed it. It does not move between WhatsApp and the web.',
  mediaClientControlled:
    'Whether a voice note or video plays, and how, is decided by your device and WhatsApp, not by us.',
  mediaUnavailable: 'This media cannot be shown in WhatsApp. A text version is shown instead.',
  flowUnavailable: 'The in-chat form is not available. Continue here in the portal instead.',
} as const;

export type HandoffCopy = { [Key in keyof typeof english]: string };

export function handoffCopy(locale: string): { copy: HandoffCopy; translated: boolean } {
  return { copy: english, translated: locale === 'en' };
}
