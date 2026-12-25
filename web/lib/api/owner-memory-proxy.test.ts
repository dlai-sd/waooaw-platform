/** @jest-environment node */

// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6)
// Constitutional basis: C-059

import { ownerMemoryRouteAllowed } from './owner-memory-proxy';

describe('ownerMemoryRouteAllowed', () => {
  it('allows only the list, the correction and the retraction routes', () => {
    expect(ownerMemoryRouteAllowed('GET', [])).toBe(true);
    expect(ownerMemoryRouteAllowed('POST', ['corrections'])).toBe(true);
    expect(ownerMemoryRouteAllowed('POST', ['retractions'])).toBe(true);
    expect(ownerMemoryRouteAllowed('POST', [])).toBe(false);
    expect(ownerMemoryRouteAllowed('GET', ['corrections'])).toBe(false);
    expect(ownerMemoryRouteAllowed('DELETE', ['retractions'])).toBe(false);
    expect(ownerMemoryRouteAllowed('POST', ['retractions', '..', 'x'])).toBe(false);
  });
});
