// Implements: work-contracts/WC-078-public-acquisition-experience-plan.md §Content And Internal Linking
// Constitutional basis: C-002 (Evidence Integrity), C-059 (Implementation Traceability)
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { getPublishedArticle, listPublishedArticles } from './blogs';
describe('public article catalogue', () => {
  it('contains only published articles with real dates', () =>
    expect(
      listPublishedArticles().every((article) => article.state === 'published' && Boolean(article.modifiedAt))
    ).toBe(true));
  it('returns no publication for unknown slugs', () => expect(getPublishedArticle('draft-or-missing')).toBeUndefined());
  it('links the working papers article to papers that ship with the web image', () => {
    const article = getPublishedArticle('designing-a-digital-marketing-professional');
    expect(article?.papersHref).toBe('/dma-brainstorm/index.html');
    expect(existsSync(join(process.cwd(), '..', 'strategy', 'dma-brainstorm', 'index.html'))).toBe(true);
  });
});
