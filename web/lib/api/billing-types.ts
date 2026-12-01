// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
// Constitutional basis: C-023, C-049, C-059, C-063

/** What the Business Platform tells a signed-in customer about billing; every figure is the billing owner's. */

export type BillingState = 'NOT_STARTED' | 'ACTIVE' | 'PAUSED' | 'SUSPENDED' | 'TERMINATING' | 'TERMINATED' | 'LAPSED';

export interface BillingPlan {
  packageCode: string;
  displayName: string;
  priceInclGstPaise: number;
  gstRatePercent?: number;
  billingPeriodDays: number;
}

export interface RenewalOrder {
  orderId: string;
  amountPaise: number;
  currency: 'INR';
  checkoutKey: string;
}

export type BillingRenewal =
  | { state: 'ENDING'; endsAt: string }
  | { state: 'PAID' | 'PAID_FROM_CREDIT'; nextPeriodStart: string; feePaidPaise: number }
  | { state: 'SUSPENDED'; graceEndedAt: string | null; order: RenewalOrder | null }
  | { state: 'GRACE'; graceEndsAt: string | null; stopsOn: string; order: RenewalOrder | null }
  | {
      state: 'PAYMENT_DUE';
      dueBy: string;
      graceDays: number | null;
      graceEndsAtIfUnpaid: string | null;
      order: RenewalOrder | null;
      overdue: boolean;
    }
  | {
      state: 'UPCOMING' | 'FROM_CREDIT';
      renewsAt: string;
      pricePaise: number | null;
      creditPaise: number | null;
      amountDuePaise: number | null;
    };

export interface BillingRules {
  pauseMaxDays: number;
  exportWindowDays: number;
  priceChangeNoticeDays: number;
}

export interface PriceNotice {
  status: 'NOTIFIED' | 'ACKNOWLEDGED';
  currentPricePaise: number;
  newPricePaise: number;
  notifiedAt: string;
  effectiveFrom: string;
}

export interface HireBilling {
  state: BillingState;
  plan?: BillingPlan | null;
  feePaidPaise?: number;
  periodStart?: string;
  periodEnd?: string;
  nextRenewalAt?: string | null;
  pauseEndsAt?: string | null;
  creditAvailablePaise?: number;
  lockedPrice?: {
    priceInclGstPaise: number | null;
    renewalPriceInclGstPaise: number | null;
    packageOnSale: boolean;
    notice: PriceNotice | null;
  };
  scheduledChange?: (BillingPlan & { effectiveAt: string }) | null;
  termination?: { endsAt: string; exportAvailableUntil: string } | null;
  exportWindow?: { state: 'NOT_APPLICABLE' | 'OPEN' | 'CLOSED'; availableUntil: string | null };
  renewal?: BillingRenewal;
  rules: BillingRules;
}

export interface AllowanceComponent {
  componentId: string;
  label: string;
  remaining: number;
  quantity: number;
}

export interface BillingHire {
  relationshipId: string;
  agentName: string;
  relationshipState: string;
  canManage: boolean;
  billingAvailable: boolean;
  billing: HireBilling | null;
  allowance: { used: string | null; left: string | null; components: AllowanceComponent[] } | null;
}

export interface BillingDocument {
  documentId: string;
  documentNumber: string;
  documentKind: 'TAX_INVOICE' | 'CREDIT_NOTE';
  issuedAt: string;
  totalPaise: number;
  originalDocumentId: string | null;
}

export interface BillingOverview {
  schemaVersion: '1.0';
  hires: BillingHire[];
  documentsAvailable: boolean;
  documents: BillingDocument[];
}

export type ChangeKind = 'PAUSE' | 'RESUME' | 'TERMINATE' | 'UPGRADE' | 'DOWNGRADE';

export interface ChangeRequest {
  kind: ChangeKind;
  targetPackageCode?: string;
}

export interface Consequence {
  commandKind: string;
  status: 'COMPLETED' | 'PENDING' | 'REJECTED' | 'BLOCKED' | 'UNAVAILABLE';
  effectiveAt?: string;
  creditFeePaise?: number;
  refundFeePaise?: number;
  proratedFeeDifferencePaise?: number | null;
  exportAvailableUntil?: string;
  pauseEndsAt?: string;
  alreadyScheduled?: boolean;
  currentPlan?: BillingPlan;
  targetPlan?: BillingPlan;
  plan?: BillingPlan;
  blockedReason?: string;
  blockedReasonText?: string;
  rules: BillingRules;
}

export interface ChangeReceipt {
  commandId: string | null;
  commandKind: string;
  status: string;
  replayed: boolean;
  effectiveAt: string | null;
  creditFeePaise: number | null;
  refundFeePaise: number | null;
  proratedFeeDifferencePaise: number | null;
  exportAvailableUntil: string | null;
  blockedReason?: string;
}

export interface PlanChoice {
  packageCode: string;
  displayName: string;
  priceInclGstPaise: number;
  billingPeriodDays: number;
}

const isObject = (value: unknown): value is Record<string, unknown> =>
  value !== null && typeof value === 'object' && !Array.isArray(value);

export function isBillingOverview(value: unknown): value is BillingOverview {
  return (
    isObject(value) &&
    value.schemaVersion === '1.0' &&
    Array.isArray(value.hires) &&
    Array.isArray(value.documents) &&
    typeof value.documentsAvailable === 'boolean'
  );
}

export function isConsequence(value: unknown): value is Consequence {
  return isObject(value) && typeof value.commandKind === 'string' && typeof value.status === 'string';
}

export function isChangeReceipt(value: unknown): value is ChangeReceipt {
  return isObject(value) && typeof value.commandKind === 'string' && typeof value.status === 'string';
}

/** The legal name, state, optional GSTIN and address a tax invoice is issued to (WC188-R003). */
export interface BillingProfile {
  legalName: string;
  gstin: string | null;
  address: string | null;
  stateCode: string;
  updatedAt?: string;
}

export interface BillingProfileResponse {
  schemaVersion: string;
  profile: BillingProfile | null;
  suggestedName?: string | null;
}

export function isBillingProfileResponse(value: unknown): value is BillingProfileResponse {
  return (
    isObject(value) &&
    value.schemaVersion === '1.0' &&
    (value.profile === null || (isObject(value.profile) && typeof value.profile.legalName === 'string'))
  );
}

/** A payment needs the buyer's name and state, because the invoice cannot be edited after it is issued. */
export function isBillingProfileComplete(profile: BillingProfile | null | undefined): profile is BillingProfile {
  return Boolean(profile?.legalName.trim() && /^[0-9]{2}$/.test(profile.stateCode));
}
