// Implements: work-contracts/WC-078-public-acquisition-experience-plan.md §Crawl And Sitemap
// Constitutional basis: C-059 (Implementation Traceability)
import type { MetadataRoute } from 'next';
import { listPublishedArticles } from '@/config/blogs';
import { listPublicProfessionals } from '@/config/professionals';
import { absoluteUrl } from '@/config/site';
export default function sitemap(): MetadataRoute.Sitemap {
  const fixed = [
    '',
    '/professionals',
    '/blogs',
    '/about',
    '/contact',
    '/careers',
    '/press',
    '/constitution',
    '/privacy',
    '/data-deletion',
    '/terms',
    '/cookies',
    '/refund',
    '/grievance',
  ];
  // Pages whose content changed on these dates carry them; the rest keep the date of their last real change.
  const modified: Record<string, string> = { '': '2026-12-03', '/blogs': '2026-12-03' };
  return [
    ...fixed.map((path) => ({
      url: absoluteUrl(path || '/'),
      lastModified: modified[path] ?? '2026-08-30',
    })),
    ...listPublicProfessionals().map(({ slug, modifiedAt }) => ({
      url: absoluteUrl(`/professionals/${slug}`),
      lastModified: modifiedAt,
    })),
    ...listPublishedArticles().map(({ slug, modifiedAt }) => ({
      url: absoluteUrl(`/blogs/${slug}`),
      lastModified: modifiedAt,
    })),
  ];
}
