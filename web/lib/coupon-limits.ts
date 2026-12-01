// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R009
// Constitutional basis: C-023, C-059, C-088

import { formatInr } from '@/lib/pricing-admin-client';
import type { CouponPackage } from '@/lib/pricing-admin-types';

export type CouponDiscount = { percent?: number; amountPaise?: number; capPaise?: number };

const unique = (values: string[]) => [...new Set(values)].sort((a, b) => a.localeCompare(b));

export function agentTypesOf(packages: readonly CouponPackage[]): string[] {
  return unique(packages.map((item) => item.agentType));
}

export function agentVersionsOf(packages: readonly CouponPackage[], agentType: string): string[] {
  return unique(packages.filter((item) => item.agentType === agentType).map((item) => item.agentVersion));
}

export function packagesOf(
  packages: readonly CouponPackage[],
  agentType: string,
  agentVersion: string
): CouponPackage[] {
  return packages.filter((item) => item.agentType === agentType && item.agentVersion === agentVersion);
}

// The package with the lowest workable discount sets the limit, because the submit check holds every package.
export function tightestPackage(packages: readonly CouponPackage[]): CouponPackage | null {
  return packages.reduce<CouponPackage | null>(
    (tightest, item) =>
      tightest === null || item.highestWorkableDiscountPaise < tightest.highestWorkableDiscountPaise ? item : tightest,
    null
  );
}

export function limitText(item: CouponPackage, packageCount: number): string {
  const scope = packageCount > 1 ? ` (package ${item.packageCode})` : '';
  return (
    `Highest workable discount${scope}: ${item.highestWorkablePercent}% or ${formatInr(item.highestWorkableDiscountPaise)} ` +
    `of the ${formatInr(item.priceInclGstPaise)} price. The cost floor is ${formatInr(item.costFloorPaise)}.`
  );
}

// Half up, as the billing engine rounds the discount of a percentage coupon.
function discountOn(price: number, discount: CouponDiscount): number {
  const raw =
    discount.percent !== undefined ? Math.floor((price * discount.percent + 50) / 100) : (discount.amountPaise ?? 0);
  return Math.min(discount.capPaise === undefined ? raw : Math.min(raw, discount.capPaise), price);
}

// The reason a discount cannot work, or null; it mirrors the billing engine's cost-floor check on the same limits.
export function refusalFor(packages: readonly CouponPackage[], discount: CouponDiscount): string | null {
  for (const item of packages) {
    if (discountOn(item.priceInclGstPaise, discount) <= item.highestWorkableDiscountPaise) continue;
    const asked =
      discount.percent !== undefined
        ? `A ${discount.percent}% discount`
        : `An amount off of ${formatInr(discount.amountPaise ?? 0)}`;
    return (
      `${asked} takes the price of package ${item.packageCode} below its cost floor of ${formatInr(item.costFloorPaise)}. ` +
      `The highest workable discount is ${item.highestWorkablePercent}% (${formatInr(item.highestWorkableDiscountPaise)}).`
    );
  }
  return null;
}
