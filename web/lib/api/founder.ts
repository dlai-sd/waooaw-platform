// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012, WC186-R013, WC186-R014, WC186-R015
// Constitutional basis: C-023, C-049, C-059, C-063, C-088

export type PaymentState = 'PAID' | 'FAILED' | 'PENDING' | 'NO_CHARGE' | 'NOT_RECORDED';
export type RenewalState =
  | 'ENDED'
  | 'SUSPENDED'
  | 'IN_GRACE'
  | 'AWAITING_PAYMENT'
  | 'RENEWED_FROM_CREDIT'
  | 'DUE_SOON'
  | 'PAID_UP';
export type AgentState = 'WORKING' | 'PAUSED' | 'SUSPENDED' | 'ENDED' | 'UNKNOWN';

export type FounderHire = {
  tenantId: string;
  relationshipId: string;
  customer: { name: string | null; customerId: string | null };
  agentType: string | null;
  plan: {
    versionId: string;
    packageCode: string | null;
    displayName: string | null;
    pricePaise: number | null;
    billingPeriodDays: number | null;
  };
  hiredAt: string | null;
  periodStart: string | null;
  periodEnd: string | null;
  feePaidPaise: number;
  paymentState: PaymentState;
  renewalState: RenewalState;
  graceUntil: string | null;
  agentState: AgentState;
  invoices: number;
  invoicedPaise: number;
  creditNotes: number;
};

export type HireInvoice = {
  documentId: string;
  documentKind: 'TAX_INVOICE' | 'CREDIT_NOTE';
  documentNumber: string;
  issuedAt: string;
  totalPaise: number;
  billToName: string | null;
};

export type HireEvent = { kind: string; at: string | null; amountPaise: number | null; detail: string | null };

export type HireDetail = { hire: FounderHire; invoices: HireInvoice[]; events: HireEvent[] };

export type ChecklistState = 'MET' | 'NOT_MET' | 'FOUNDER_TO_CONFIRM';
export type ChecklistItem = { id: string; label: string; state: ChecklistState; detail: string };

export type GateChange = {
  realMoneyEnabled: boolean;
  environment: string;
  changedBy: string;
  stepUp: boolean;
  reason: string;
  changedAt: string | null;
};

export type RefundRequest = {
  kind: 'FEE_REFUND' | 'CAPTURE_REFUND';
  reference: string;
  tenantId: string | null;
  relationshipId: string | null;
  amountPaise: number;
  status: string;
  at: string | null;
  open: boolean;
};

export type MoneyOverview = {
  gate: {
    environment: string;
    paymentMode: string;
    realMoneyEnabled: boolean;
    changedBy: string | null;
    changedAt: string | null;
    reason: string | null;
    canTurnOn: boolean;
    turnOnBlockedReason: string | null;
    history: GateChange[];
  };
  chargeBlockedByDiscrepancy: boolean;
  openDiscrepancies: number;
  refundRequests: RefundRequest[];
  goLive: { checklist: ChecklistItem[]; cleanReconciliationDays: number; demoHireRuns: number };
};

export type TaxDocument = {
  documentId: string;
  documentKind: 'TAX_INVOICE' | 'CREDIT_NOTE';
  documentNumber: string;
  issuedAt: string;
  billTo: { name?: string | null; legalName?: string | null };
  totalPaise: number;
  originalDocumentId?: string | null;
};

export type MoneyDiscrepancy = {
  discrepancyId: string;
  kind: string;
  reference: string;
  expectedPaise: number;
  observedPaise: number;
  detectedAt: string;
  resolvedAt: string | null;
  resolvedBy: string | null;
};

export type FounderAlert = {
  code: string;
  kind:
    | 'PAYMENT_FAILED'
    | 'RENEWAL_IN_GRACE'
    | 'REFUND_REQUESTED'
    | 'DISCREPANCY_OPEN'
    | 'PRICING_AWAITING_AUTHORIZATION';
  eventKey: string;
  summary: string;
  actionPath: string;
  occurredAt: string | null;
  raisedAt: string;
  newlyRaised: boolean;
  acknowledged: boolean;
};

export type PackageHireImpact = {
  versionId: string;
  package: { displayName: string | null; pricePaise: number | null };
  onSale: boolean;
  hiresKeepingLockedPrice: number;
  lockedPricePaise: number | null;
};

export type FounderProblem = { code?: string; detail?: string; status?: number };

export type FounderResult<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; problem: FounderProblem };

export const paymentStateText: Record<PaymentState, string> = {
  PAID: 'Paid',
  FAILED: 'Payment failed',
  PENDING: 'Payment pending',
  NO_CHARGE: 'No charge (coupon)',
  NOT_RECORDED: 'Not recorded',
};

export const renewalStateText: Record<RenewalState, string> = {
  PAID_UP: 'Paid up',
  DUE_SOON: 'Renewal due soon',
  AWAITING_PAYMENT: 'Renewal awaiting payment',
  RENEWED_FROM_CREDIT: 'Renewed from credit',
  IN_GRACE: 'In grace: unpaid',
  SUSPENDED: 'Suspended',
  ENDED: 'Ended',
};

export const agentStateText: Record<AgentState, string> = {
  WORKING: 'Working',
  PAUSED: 'Paused',
  SUSPENDED: 'Suspended',
  ENDED: 'Ended',
  UNKNOWN: 'Unknown',
};

export const checklistStateText: Record<ChecklistState, string> = {
  MET: 'Done',
  NOT_MET: 'Missing',
  FOUNDER_TO_CONFIRM: 'Yours to confirm',
};

const problemMessages: Record<string, string> = {
  FOUNDER_FORBIDDEN: 'Only the Founder may do this.',
  FOUNDER_STEP_UP_REQUIRED: 'Confirm your identity again with a fresh sign-in, then retry.',
  MONEY_GATE_STEP_UP_REQUIRED: 'Turning real money on needs a fresh sign-in. Sign in again, then retry.',
  MONEY_GATE_NOT_PRODUCTION: 'Real money can be turned on only in Production, in LIVE mode.',
  MONEY_GATE_REASON_REQUIRED: 'Write the reason first.',
  MONEY_RESOLUTION_EVIDENCE_REQUIRED: 'Resolving a discrepancy needs an evidence id.',
  MONEY_DISCREPANCY_NOT_OPEN: 'That discrepancy is already resolved.',
  FOUNDER_REQUEST_INVALID: 'The request was not valid. Check the fields and try again.',
  PRICING_REQUEST_INVALID: 'The request was not valid. Check the fields and try again.',
  FOUNDER_RATE_LIMITED: 'Too many changes in a minute. Wait and try again.',
  FOUNDER_NOT_FOUND: 'That record no longer exists.',
  MONEY_NOT_FOUND: 'That record no longer exists.',
};

export function founderProblemText(problem: FounderProblem): string {
  return problemMessages[problem.code ?? ''] ?? 'The billing service is unavailable. Try again shortly.';
}

export function isStepUpProblem(problem: FounderProblem): boolean {
  return problem.code === 'FOUNDER_STEP_UP_REQUIRED' || problem.code === 'MONEY_GATE_STEP_UP_REQUIRED';
}

export function formatPaise(paise: number | null | undefined): string {
  if (typeof paise !== 'number' || !Number.isFinite(paise)) return 'Not recorded';
  return `INR ${(paise / 100).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatWhen(value: string | null | undefined): string {
  if (!value) return 'Not recorded';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Not recorded' : `${date.toISOString().replace('T', ' ').slice(0, 16)} UTC`;
}

// The name on the customer's billing profile when there is one; otherwise the customer's reference, so a row is never anonymous.
export function customerLine(customer: FounderHire['customer']): string {
  if (customer.name) return customer.name;
  return customer.customerId ? `Customer ${customer.customerId.slice(0, 8)}` : 'Customer not recorded';
}

// The screen that deals with an alert; the Business Platform sends it too, this keeps a stale value from leading nowhere.
export function alertTarget(alert: Pick<FounderAlert, 'kind' | 'actionPath'>): string {
  if (alert.kind === 'PRICING_AWAITING_AUTHORIZATION')
    return pricingWaitingTarget(alert.actionPath) ?? '/admin/pricing';
  if (/^\/admin\/(sales|money)(\/[0-9a-f-]{36})?$/i.test(alert.actionPath)) return alert.actionPath;
  return alert.kind === 'PAYMENT_FAILED' || alert.kind === 'RENEWAL_IN_GRACE' ? '/admin/sales' : '/admin/money';
}

// A waiting pricing version opens on its own page with the Authorize dialog open; anything else is not followed.
export function pricingWaitingTarget(path: string): string | null {
  const id = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
  const pattern = new RegExp(
    `^/admin/pricing/(?:(?:rates|coupons)\\?authorize=${id}|packages/${id}\\?tab=review&authorize=1)$`,
    'i'
  );
  return pattern.test(path) ? path : null;
}

export const alertKindText: Record<FounderAlert['kind'], string> = {
  PAYMENT_FAILED: 'Payment failed',
  RENEWAL_IN_GRACE: 'Renewal in grace',
  REFUND_REQUESTED: 'Refund requested',
  DISCREPANCY_OPEN: 'Money discrepancy',
  PRICING_AWAITING_AUTHORIZATION: 'Waiting for your authorization',
};

// Operations lists every operator page by its signal code; a Founder alert carries its kind in that code.
export function founderAlertSignalTarget(signal: string): string | null {
  const match =
    /^FOUNDER_(PAYMENT_FAILED|RENEWAL_IN_GRACE|REFUND_REQUESTED|DISCREPANCY_OPEN|PRICING_AWAITING_AUTHORIZATION)_[0-9A-F]{16}$/.exec(
      signal
    );
  if (!match) return null;
  if (match[1] === 'PRICING_AWAITING_AUTHORIZATION') return '/admin/pricing';
  return match[1] === 'PAYMENT_FAILED' || match[1] === 'RENEWAL_IN_GRACE' ? '/admin/sales' : '/admin/money';
}
