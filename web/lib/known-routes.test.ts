/** @jest-environment node */

// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004
// Constitutional basis: C-059, C-063, C-101

import { readdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import { knownRoutes } from '@/config/known-routes';
import { isKnownRoute, isPassThroughPath, routeMatches } from './known-routes';

const appDirectory = join(__dirname, '..', 'app');
const sourceFile = /\.(?:tsx|ts|jsx|js)$/;
const metadataRoutes: Record<string, string> = {
  robots: 'robots.txt',
  sitemap: 'sitemap.xml',
  manifest: 'manifest.webmanifest',
};

function filesUnder(directory: string): string[] {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? filesUnder(join(directory, entry.name)) : [join(directory, entry.name)]
  );
}

// The same rules as scripts/generate_web_route_list.py, so the list cannot drift from the pages.
function routesInApp(): string[] {
  const routes = new Set<string>();
  for (const file of filesUnder(appDirectory)) {
    const parts = relative(appDirectory, file).split(/[\\/]/);
    const name = parts.pop() ?? '';
    if (!sourceFile.test(name)) continue;
    const stem = name.replace(sourceFile, '');
    const leaf = stem === 'page' || stem === 'route' ? '' : metadataRoutes[stem];
    if (leaf === undefined) continue;
    if (parts.some((part) => part.startsWith('@') || /^\(\.{1,3}\)/.test(part) || part.startsWith('_'))) continue;
    const segments = parts.filter((part) => !(part.startsWith('(') && part.endsWith(')')));
    if (leaf) segments.push(leaf);
    if (segments[0] === 'api' || segments[0] === '_next') continue;
    routes.add(`/${segments.join('/')}`);
  }
  return [...routes].sort();
}

describe('the known route list (WC222-R004)', () => {
  it('is up to date with the app directory; run scripts/generate_web_route_list.py when this fails', () => {
    expect([...knownRoutes].sort()).toEqual(routesInApp());
  });

  it('lists the pages a customer and a visitor reach, and none of the framework addresses', () => {
    for (const route of [
      '/',
      '/marketplace',
      '/settings',
      '/login',
      '/robots.txt',
      '/sitemap.xml',
      '/manifest.webmanifest',
    ])
      expect(knownRoutes).toContain(route);
    expect(knownRoutes.some((route) => route.startsWith('/api') || route.startsWith('/_next'))).toBe(false);
    expect(knownRoutes.some((route) => route.includes('@') || route.includes('(') || route.includes('catchAll'))).toBe(
      false
    );
  });
});

describe('isKnownRoute', () => {
  it('knows listed pages, with or without a trailing slash, and a dynamic segment of one name', () => {
    expect(isKnownRoute('/')).toBe(true);
    expect(isKnownRoute('/alerts')).toBe(true);
    expect(isKnownRoute('/alerts/')).toBe(true);
    expect(isKnownRoute('/marketplace/some-agent')).toBe(true);
    expect(isKnownRoute('/relationships/0f5d4d3a/native')).toBe(true);
    expect(isKnownRoute('/professionals/mine/selection')).toBe(true);
  });

  it('does not know an address that matches no page', () => {
    for (const path of [
      '/nope',
      '/alerts/extra',
      '/marketplace/a/b',
      '/relationships/x/native/y',
      '//alerts',
      '/settings//',
      '/wp-login',
    ])
      expect(isKnownRoute(path)).toBe(false);
  });

  it('reads [name], [...name] and [[...name]] as Next.js does', () => {
    expect(routeMatches('/a/[id]', '/a/1')).toBe(true);
    expect(routeMatches('/a/[id]', '/a')).toBe(false);
    expect(routeMatches('/a/[...rest]', '/a/1/2')).toBe(true);
    expect(routeMatches('/a/[...rest]', '/a')).toBe(false);
    expect(routeMatches('/a/[[...rest]]', '/a')).toBe(true);
    expect(routeMatches('/a/[[...rest]]', '/a/1/2')).toBe(true);
    expect(routeMatches('/a/[[...rest]]', '/b')).toBe(false);
  });
});

describe('isPassThroughPath', () => {
  it('lets framework, API and static addresses reach the server', () => {
    for (const path of [
      '/_next/static/chunks/app.js',
      '/_next/data/build/x.json',
      '/api/health/live',
      '/favicon.ico',
      '/robots.txt',
      '/sitemap.xml',
      '/manifest.webmanifest',
      '/waooaw-platform-logo.png',
      '/landing/hero-1-448.webp',
      '/og/home.png',
      '/dma-brainstorm/index.html',
      '/sw.js',
    ])
      expect(isPassThroughPath(path)).toBe(true);
  });

  it('does not let an extension-less page address through', () => {
    for (const path of ['/', '/nope', '/marketplace/some-agent', '/apiary', '/_nextly'])
      expect(isPassThroughPath(path)).toBe(false);
  });
});
