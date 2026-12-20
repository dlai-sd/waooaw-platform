// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004
// Constitutional basis: C-059, C-063, C-101

import { knownRoutes } from '@/config/known-routes';

// A malformed percent sequence stays as it is; URLSearchParams decodes leniently and never throws ('+' is kept as a plus).
const decode = (segment: string): string =>
  new URLSearchParams(`x=${segment.replaceAll('+', '%2B')}`).get('x') ?? segment;

// The segments of an address; one trailing slash is the same page, any other empty segment is not a page.
function segmentsOf(pathname: string): string[] | null {
  if (!pathname.startsWith('/')) return null;
  const parts = pathname.slice(1).split('/');
  if (parts.length > 1 && parts[parts.length - 1] === '') parts.pop();
  if (parts.length === 1 && parts[0] === '') return [];
  return parts.some((part) => part === '') ? null : parts.map(decode);
}

// [name] is one segment, [...name] is one or more, [[...name]] is none or more; anything else is written out.
export function routeMatches(route: string, pathname: string): boolean {
  const actual = segmentsOf(pathname);
  if (!actual) return false;
  const pattern = route === '/' ? [] : route.slice(1).split('/');
  for (let index = 0; index < pattern.length; index += 1) {
    const part = pattern[index];
    if (/^\[\[\.\.\..+\]\]$/.test(part)) return true;
    if (/^\[\.\.\..+\]$/.test(part)) return actual.length > index;
    if (index >= actual.length) return false;
    if (!/^\[.+\]$/.test(part) && part !== actual[index]) return false;
  }
  return pattern.length === actual.length;
}

export function isKnownRoute(pathname: string, routes: readonly string[] = knownRoutes): boolean {
  return routes.some((route) => routeMatches(route, pathname));
}

// Framework and static addresses are not pages of ours: /_next and /api, a file with an extension (public assets, the favicon,
// robots.txt, sitemap.xml, manifest.webmanifest, scripts, images), and the development overlay.
export function isPassThroughPath(pathname: string): boolean {
  if (pathname === '/api' || pathname === '/_next') return true;
  if (pathname.startsWith('/api/') || pathname.startsWith('/_next/') || pathname.startsWith('/__nextjs')) return true;
  const last = pathname.split('/').pop() ?? '';
  return /\.[A-Za-z0-9]{1,12}$/.test(last);
}
