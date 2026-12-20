// Implements: work-contracts/WC-221-ai-native-trial-recovery.md S-07, A-01
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { PAGE_DESCRIPTION_LIMIT, documentTitleFor, pageMeta, pageRegistry } from './page-registry';

function pageRoutes(directory: string, prefix = ''): string[] {
  const found: string[] = [];
  for (const name of readdirSync(directory)) {
    const full = path.join(directory, name);
    if (statSync(full).isDirectory()) {
      const isGroup = name.startsWith('(') && name.endsWith(')');
      if (name.startsWith('@') || name.startsWith('_') || name === 'api') continue;
      found.push(...pageRoutes(full, isGroup ? prefix : `${prefix}/${name}`));
    } else if (name === 'page.tsx') {
      found.push(prefix || '/');
    }
  }
  return found;
}

describe('the page registry', () => {
  it('keeps every description to one short line', () => {
    for (const entry of pageRegistry) {
      expect(entry.title.trim()).not.toBe('');
      expect(entry.description.length).toBeLessThanOrEqual(PAGE_DESCRIPTION_LIMIT);
      expect(entry.description).not.toMatch(/\n/);
    }
  });

  it('has each route once', () => {
    const routes = pageRegistry.map((entry) => entry.route);
    expect(new Set(routes).size).toBe(routes.length);
  });

  it('names the customer, Founder and admin pages', () => {
    expect(pageMeta('/marketplace')?.title).toBe('Marketplace');
    expect(pageMeta('/professionals/mine')?.title).toBe('My agents');
    expect(pageMeta('/alerts')?.title).toBe('Alerts');
    expect(pageMeta('/settings')?.title).toBe('Settings');
    expect(pageMeta('/profile')?.title).toBe('Profile');
    expect(pageMeta('/billing')?.title).toBe('Billing');
    expect(pageMeta('/founder')?.title).toBe('Founder home');
    expect(pageMeta('/founder/access')?.title).toBe('Staff access');
    expect(pageMeta('/founder/switches')?.title).toBe('Feature switches');
    expect(pageMeta('/founder/trials')?.title).toBe('Trial economics');
    expect(pageMeta('/admin/operations')?.title).toBe('Operations');
  });

  it('matches a route with a changing part and prefers the more specific route', () => {
    const id = '3fc3bdb1-0000-4000-8000-000000000000';
    expect(pageMeta(`/relationships/${id}/native`)?.title).toBe('Our professional at work');
    expect(pageMeta(`/relationships/${id}`)?.title).toBe('Agent details');
    expect(pageMeta('/admin/pricing/packages/new')?.title).toBe('New package');
    expect(pageMeta(`/admin/pricing/packages/${id}`)?.title).toBe('Package');
    expect(pageMeta('/marketplace/digital-marketing')?.title).toBe('Professional');
  });

  it('ignores a trailing slash, a query and a hash, and knows nothing about a route that is not registered', () => {
    expect(pageMeta('/alerts/')?.title).toBe('Alerts');
    expect(pageMeta('/founder/switches?switch=trial_economics#x')?.title).toBe('Feature switches');
    expect(pageMeta('/')).toBeNull();
    expect(pageMeta('/not-a-page')).toBeNull();
    expect(pageMeta('/admin/pricing/unknown/deeper/still')).toBeNull();
  });

  it('builds the tab title as title and product name', () => {
    expect(documentTitleFor('/billing')).toBe('Billing | WAOOAW');
    expect(documentTitleFor('/not-a-page')).toBeNull();
  });

  it('covers every signed-in page the application has', () => {
    const root = path.join(process.cwd(), 'app');
    const routes = [...pageRoutes(path.join(root, '(application)')), ...pageRoutes(path.join(root, '(founder)'))];
    expect(routes.length).toBeGreaterThan(20);
    const missing = routes.filter((route) => pageMeta(route.replace(/\[[^\]]+\]/g, 'x')) === null);
    expect(missing).toEqual([]);
  });
});
