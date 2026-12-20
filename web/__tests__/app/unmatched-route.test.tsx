// Implements: work-contracts/WC-221-ai-native-trial-recovery.md A-10 (unknown addresses answer HTTP 404)
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { existsSync } from 'node:fs';
import { join } from 'node:path';
import UnmatchedRoute from '@/app/[...unmatched]/page';

const mockNotFound = jest.fn(() => {
  throw new Error('NEXT_HTTP_ERROR_FALLBACK;404');
});
jest.mock('next/navigation', () => ({ notFound: () => mockNotFound() }));

describe('an address with no page', () => {
  it('throws the framework not-found, which answers HTTP 404 and draws the Page not found view', () => {
    expect(() => UnmatchedRoute()).toThrow('NEXT_HTTP_ERROR_FALLBACK;404');
    expect(mockNotFound).toHaveBeenCalledTimes(1);
  });

  it('keeps the not-found view at the root and has no page named blog', () => {
    const app = join(__dirname, '../../app');
    expect(existsSync(join(app, 'not-found.tsx'))).toBe(true);
    expect(existsSync(join(app, '(public)', 'blog'))).toBe(false);
  });
});
