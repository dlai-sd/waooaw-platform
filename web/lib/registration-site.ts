// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008)
// Constitutional basis: C-001, C-059, C-101
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003
// Constitutional basis: C-059, C-063, C-101
'use client';

// Our website, optionally given at sign-up so the trial start can carry it. The identity registration does not carry a website, so
// it is kept in this browser session only and never sent to the registration: it reaches the platform only with the consent record
// of the trial terms checkbox, which is where it is recorded. A new session starts without it.
const siteKey = 'waooaw:native:registration-website';
const MOST_CHARACTERS = 300;

export function rememberOurWebsite(raw: string): void {
  try {
    const value = raw.trim().slice(0, MOST_CHARACTERS);
    if (value) window.sessionStorage.setItem(siteKey, value);
    else window.sessionStorage.removeItem(siteKey);
  } catch {
    // Without storage the agent simply asks for it in the conversation.
  }
}

export function readOurWebsite(): string {
  try {
    return window.sessionStorage.getItem(siteKey) ?? '';
  } catch {
    return '';
  }
}

export function forgetOurWebsite(): void {
  try {
    window.sessionStorage.removeItem(siteKey);
  } catch {
    // Nothing was kept.
  }
}

const hostName = /^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/i;

// An http(s) address, or a bare domain such as example.com, which is read as https. Empty is allowed. Anything else is not a website.
export function checkOurWebsite(raw: string): { valid: boolean; value: string } {
  const typed = raw.trim();
  if (!typed) return { valid: true, value: '' };
  if (typed.length > MOST_CHARACTERS || /\s/.test(typed)) return { valid: false, value: typed };
  const hasScheme = /^[a-z][a-z0-9+.-]*:\/\//i.test(typed);
  if (hasScheme && !/^https?:\/\//i.test(typed)) return { valid: false, value: typed };
  const candidate = hasScheme ? typed : `https://${typed}`;
  try {
    const url = new URL(candidate);
    const usable = (url.protocol === 'https:' || url.protocol === 'http:') && !url.username && !url.password;
    return usable && hostName.test(url.hostname) ? { valid: true, value: candidate } : { valid: false, value: typed };
  } catch {
    return { valid: false, value: typed };
  }
}
