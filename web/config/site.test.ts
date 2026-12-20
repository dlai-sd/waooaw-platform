// Implements: work-contracts/WC-221-ai-native-trial-recovery.md P-07 (one trial length), A-10 (no link to a missing page)
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { siteConfig, TRIAL_DAYS } from './site';

const root = join(__dirname, '..');
const walk = (dir: string): string[] =>
  readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? walk(join(dir, entry.name)) : [join(dir, entry.name)]
  );
const sources = (dir: string) =>
  walk(join(root, dir)).filter((file) => /\.(tsx?)$/.test(file) && !/\.test\./.test(file));

// The public texts: the site configuration, the public home catalogue and search text, the public components and the public pages.
const publicTextFiles = [
  join(root, 'config/site.ts'),
  join(root, 'lib/public-home-content.ts'),
  join(root, 'lib/public-seo.ts'),
  ...sources('components/public'),
  ...sources('app/(public)'),
];

describe('one trial length for every public text (P-07)', () => {
  it('is the 14 days the agent trial policy and the trial card state', () => {
    expect(TRIAL_DAYS).toBe(14);
  });

  it('builds the announcement from the constant', () => {
    expect(siteConfig.announcement.headline).toBe(`Try WAOOAW AI Agents free for ${TRIAL_DAYS} days`);
    expect(siteConfig.announcement.headline).not.toMatch(/\b7 days\b/);
  });

  it('writes no other trial length in any public text', () => {
    const offenders = publicTextFiles.flatMap((file) =>
      readFileSync(file, 'utf8')
        .split('\n')
        .filter((line) => /trial|free/i.test(line))
        .flatMap((line) =>
          [...line.matchAll(/\b(\d+)[- ]days?\b/gi)].map((found) => `${file}: ${line.trim()} (${found[1]})`)
        )
    );
    expect(offenders).toEqual([]);
  });

  it('keeps no seven-day wording in the public home design source', () => {
    const home = readFileSync(join(root, 'WAOOAWHome.html'), 'utf8');
    expect(home).not.toMatch(/\b7 days\b/);
    expect(home).toMatch(new RegExp(`free for ${TRIAL_DAYS} days`));
  });
});

// A route is a folder with a page; folders in brackets match any one segment, and a catch-all page answers 404, so it is not a route.
function pageRoutes(): string[][] {
  return walk(join(root, 'app'))
    .filter((file) => /[\\/]page\.tsx?$/.test(file))
    .map((file) =>
      file
        .slice(join(root, 'app').length + 1)
        .split(/[\\/]/)
        .slice(0, -1)
        .filter((segment) => !/^\(.*\)$/.test(segment) && !segment.startsWith('@'))
    )
    .filter((segments) => !segments.some((segment) => segment.startsWith('[...') || segment.startsWith('[[...')));
}

function routeExists(href: string): boolean {
  const wanted = href.split(/[?#]/)[0].split('/').filter(Boolean);
  return pageRoutes().some(
    (segments) =>
      segments.length === wanted.length &&
      segments.every((segment, index) => (segment.startsWith('[') ? true : segment === wanted[index]))
  );
}

describe('the public navigation links only to pages that exist (A-10)', () => {
  const footerLinks: ReadonlyArray<{ href: string; label: string }> = siteConfig.footerGroups.flatMap((group) => [
    ...group.links,
  ]);
  const links: ReadonlyArray<{ href: string; label: string }> = [
    ...siteConfig.publicNavigation,
    ...footerLinks,
    { href: siteConfig.announcement.href, label: siteConfig.announcement.ctaLabel },
  ];

  it.each(links.map((link) => [link.label, link.href]))('%s (%s) has a page', (_label, href) => {
    expect(routeExists(href)).toBe(true);
  });

  it('does not link to /blog, which has no page; the blog lives at /blogs', () => {
    const hrefs = links.map((link) => link.href);
    expect(hrefs).not.toContain('/blog');
    expect(routeExists('/blog')).toBe(false);
  });
});
