// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R009
// Constitutional basis: C-023, C-059, C-088

import { agentTypesOf, agentVersionsOf, packagesOf, refusalFor, tightestPackage } from '@/lib/coupon-limits';
import { couponPackagesFixture } from '@/lib/pricing-admin-test-data';

test('agent types and versions come only from the effective packages', () => {
  expect(agentTypesOf(couponPackagesFixture)).toEqual(['dma', 'seo']);
  expect(agentVersionsOf(couponPackagesFixture, 'dma')).toEqual(['v3', 'v4']);
  expect(agentVersionsOf(couponPackagesFixture, 'unknown')).toEqual([]);
  expect(packagesOf(couponPackagesFixture, 'dma', 'v4').map((item) => item.packageVersionId)).toEqual(['p2']);
});

test('the package with the lowest workable discount sets the limit', () => {
  const both = [
    couponPackagesFixture[0],
    { ...couponPackagesFixture[0], packageCode: 'TIGHT', highestWorkableDiscountPaise: 100 },
  ];
  expect(tightestPackage(both)?.packageCode).toBe('TIGHT');
  expect(tightestPackage([])).toBeNull();
});

test('a discount is refused only above the limit, with the cap and the price applied', () => {
  const starter = [couponPackagesFixture[0]];
  expect(refusalFor(starter, { percent: 88 })).toBeNull();
  expect(refusalFor(starter, { percent: 89 })).toContain('The highest workable discount is 88% (INR 1,590.60).');
  expect(refusalFor(starter, { percent: 100, capPaise: 159060 })).toBeNull();
  expect(refusalFor(starter, { amountPaise: 159060 })).toBeNull();
  expect(refusalFor(starter, { amountPaise: 159061 })).toContain('An amount off of INR 1,590.61');
  expect(refusalFor(starter, {})).toBeNull();
});
