// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

// What the browser and the server both know about "View as customer": the names, the shape of the view and the pure rules. The
// signing, the cookie and the Business Platform calls are in view-as-server.ts.

export const VIEW_AS_COOKIE = 'waooaw-view-as';
export const VIEW_AS_HEADER = 'x-waooaw-view-as';
export const VIEW_AS_SWITCH = 'founder_view_as_enabled';
export const VIEW_AS_PAGE = '/founder/view-as';
export const VIEW_AS_LANDING = '/professionals/mine';
export const VIEW_AS_MAX_AGE_SECONDS = 15 * 60;
export const VIEW_AS_LABEL_LIMIT = 80;

export type ViewAsState = { viewing: false } | { viewing: true; label: string; expiresAt: string };

export const notViewing: ViewAsState = { viewing: false };

// The pages a Founder can open while viewing: the customer pages a customer has in the menu.
export const VIEW_AS_PAGES: ReadonlyArray<{ href: string; label: string }> = [
  { href: '/professionals/mine', label: 'My agents' },
  { href: '/marketplace', label: 'Marketplace' },
  { href: '/alerts', label: 'Alerts' },
  { href: '/profile', label: 'Profile' },
  { href: '/billing', label: 'Billing' },
  { href: '/settings', label: 'Settings' },
];

// Business Platform routes that are the Founder's own, never the viewed customer's: the view header is not added to them.
const founderOwnPrefixes = ['/api/v1/founder/', '/api/v1/platform/', '/api/v1/operations', '/api/v1/admin'];

// The view applies to a signed-in customer call to the Business Platform and to nothing else.
const ORIGIN_AND_PATH = /^(https?:\/\/[^/?#\s]+)(\/[^?#]*)?/i;
export function viewAsApplies(url: string, businessPlatformUrl: string): boolean {
  const target = ORIGIN_AND_PATH.exec(url);
  const base = ORIGIN_AND_PATH.exec(businessPlatformUrl);
  if (!target || !base) return false;
  const pathname = target[2] ?? '/';
  // A path that climbs out of /api/v1/ is never a customer call, whatever a client later makes of it.
  if (/\.\.|%2e/i.test(pathname)) return false;
  if (target[1].toLowerCase() !== base[1].toLowerCase() || !pathname.startsWith('/api/v1/')) return false;
  return !founderOwnPrefixes.some((prefix) => pathname.startsWith(prefix));
}

// A label names the customer without showing the full name: the first name and the first letter of the rest, then the
// masked contact the directory already gives. It never holds a raw email or number.
export function viewAsLabel(entry: {
  displayName?: string | null;
  maskedEmail?: string | null;
  maskedMobile?: string | null;
}): string {
  const parts = (entry.displayName ?? '').replace(/\s+/g, ' ').trim().split(' ').filter(Boolean);
  const name = parts.length > 1 ? `${parts[0]} ${parts.slice(1).join(' ').charAt(0)}.` : (parts[0] ?? '');
  const contact = entry.maskedEmail ?? entry.maskedMobile ?? '';
  return cleanViewAsLabel([name, contact].filter(Boolean).join(' · ')) || 'A customer';
}

const isPrintable = (character: string) => character.charCodeAt(0) > 31 && character.charCodeAt(0) !== 127;

export function cleanViewAsLabel(value: string): string {
  return [...value]
    .map((character) => (isPrintable(character) ? character : ' '))
    .join('')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, VIEW_AS_LABEL_LIMIT);
}

export function viewAsMinutesLeft(expiresAt: string, now: number): number {
  const ends = Date.parse(expiresAt);
  return Number.isNaN(ends) ? 0 : Math.max(0, Math.ceil((ends - now) / 60_000));
}

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export const isRegistrationId = (value: unknown): value is string => typeof value === 'string' && uuid.test(value);

// Only a read is allowed while viewing. The Business Platform refuses the rest; this is the same rule for the web.
export const viewAsMethodAllowed = (method: string): boolean => ['GET', 'HEAD'].includes(method.toUpperCase());
