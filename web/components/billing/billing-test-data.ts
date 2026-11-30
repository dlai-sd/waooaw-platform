// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R007, WC186-R008, WC186-R014
// Constitutional basis: C-023, C-049, C-059

import type { BillingDocument, BillingHire, BillingOverview, BillingRules, HireBilling } from '@/lib/api/billing-types';

export const rules: BillingRules = { pauseMaxDays: 30, exportWindowDays: 90, priceChangeNoticeDays: 30 };

export const starter = {
  packageCode: 'STARTER_LIVE',
  displayName: 'Starter',
  priceInclGstPaise: 59900,
  billingPeriodDays: 30,
};

export const order = {
  orderId: 'order_abc123',
  amountPaise: 59900,
  currency: 'INR' as const,
  checkoutKey: 'rzp_test_pub',
};

export function billing(overrides: Partial<HireBilling> = {}): HireBilling {
  return {
    state: 'ACTIVE',
    plan: starter,
    feePaidPaise: 59900,
    periodStart: '2027-01-01T00:00:00Z',
    periodEnd: '2027-01-31T00:00:00Z',
    nextRenewalAt: '2027-01-31T00:00:00Z',
    creditAvailablePaise: 0,
    lockedPrice: { priceInclGstPaise: 59900, renewalPriceInclGstPaise: 59900, packageOnSale: true, notice: null },
    scheduledChange: null,
    termination: null,
    exportWindow: { state: 'NOT_APPLICABLE', availableUntil: null },
    renewal: {
      state: 'UPCOMING',
      renewsAt: '2027-01-31T00:00:00Z',
      pricePaise: 59900,
      creditPaise: 0,
      amountDuePaise: 59900,
    },
    rules,
    ...overrides,
  };
}

export function hire(overrides: Partial<BillingHire> = {}): BillingHire {
  return {
    relationshipId: '11111111-1111-4111-8111-111111111111',
    agentName: 'Digital Marketing Professional',
    relationshipState: 'ACTIVE',
    canManage: true,
    billingAvailable: true,
    billing: billing(),
    allowance: { used: '3 of 8 units used', left: '5 units left this period', components: [] },
    ...overrides,
  };
}

export const invoice: BillingDocument = {
  documentId: '22222222-2222-4222-8222-222222222222',
  documentNumber: 'WAOOAW/2026-27/000042',
  documentKind: 'TAX_INVOICE',
  issuedAt: '2027-01-01T00:00:00Z',
  totalPaise: 59900,
  originalDocumentId: null,
};

export function overview(overrides: Partial<BillingOverview> = {}): BillingOverview {
  return { schemaVersion: '1.0', hires: [hire()], documentsAvailable: true, documents: [invoice], ...overrides };
}
