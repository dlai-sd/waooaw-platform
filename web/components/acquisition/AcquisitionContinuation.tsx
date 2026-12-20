'use client';

// Implements: WC-096 §4.3 Marketplace And Disclosure
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Constitutional basis: C-059, C-063, C-101

import { CircleAlert, LoaderCircle } from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import type { PublicNoticePayload } from '@/lib/public-notice';

export type AcquisitionContinuationProps = {
  professionalType: string;
  professionalVersion: string;
  intent: 'trial' | 'hire';
  disclosureRevision: string;
  termsVersion: string;
  idempotencyKey: string;
  contractAcceptance: 'ACCEPT_EMPLOYMENT_CONTRACT';
  couponCode?: string;
  packageCode?: string;
  quoteVersion?: string;
  fromTrialId?: string;
  // The consent record of the terms checkbox, sent with a trial start (WC222-R003); absent only when a start is made without it.
  publicNotice?: PublicNoticePayload;
};

// A trial start the daily ceiling or the pause is holding back (WC220-R048); the words are the Business Platform's.
interface QueuedAdmission {
  intentId?: string;
  status: string;
  reason?: string;
  position?: number;
  messageKey?: string;
  plainMessage: string;
  expiresAt?: string;
}
const QUEUE_READ_MS = 30_000;

interface CheckoutOutcome {
  code?: string;
  outcome_kind?: string;
  checkout_intent_id?: string;
  provider_order_reference?: string;
  public_checkout_key?: string;
  amount_inr_paise?: number;
  currency?: string;
  merchant_display_name?: string;
  enabled_method_families?: string[];
  prefill_email?: string;
  resumePath?: string;
  title?: string;
  customer_safe_next_action?: string;
}

interface RazorpayCheckout {
  on(event: 'payment.failed', handler: (response: RazorpayFailureResponse) => void): void;
  open(): void;
}

interface RazorpaySuccessResponse {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}

interface RazorpayFailureResponse {
  error?: { description?: string };
}

declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => RazorpayCheckout;
  }
}

const razorpayScriptId = 'razorpay-checkout-script';
// Seconds to wait before asking again after "we are completing your Hire" (about a minute in all).
export const confirmationRetryWaits = [3, 6, 12, 24] as const;
const razorpayLogoUrl =
  'https://raw.githubusercontent.com/dlai-sd/waooaw-platform/main/web/public/waooaw-platform-logo.png';

async function loadRazorpayCheckout() {
  if (window.Razorpay) return;
  await new Promise<void>((resolve, reject) => {
    const existing = document.getElementById(razorpayScriptId) as HTMLScriptElement | null;
    const script = existing ?? document.createElement('script');
    script.addEventListener('load', () => resolve(), { once: true });
    script.addEventListener('error', () => reject(new Error('Secure Razorpay Checkout could not be loaded.')), {
      once: true,
    });
    if (!existing) {
      script.id = razorpayScriptId;
      script.src = 'https://checkout.razorpay.com/v1/checkout.js';
      script.async = true;
      document.head.appendChild(script);
    }
  });
  if (!window.Razorpay) throw new Error('Secure Razorpay Checkout could not be loaded.');
}

export function AcquisitionContinuation(props: AcquisitionContinuationProps) {
  const router = useRouter();
  const started = useRef(false);
  const [status, setStatus] = useState(
    props.intent === 'trial' ? 'Preparing your trial workspace...' : 'Opening secure Razorpay Checkout...'
  );
  const [busy, setBusy] = useState(true);
  const [retryable, setRetryable] = useState(false);
  const [registrationRequired, setRegistrationRequired] = useState(false);
  const [billingRequired, setBillingRequired] = useState(false);
  const [pendingPayment, setPendingPayment] = useState<RazorpaySuccessResponse | null>(null);
  const [queue, setQueue] = useState<QueuedAdmission | null>(null);

  // A waiting start is read again now and then: when its place is ready the start is asked for again, the same safe request.
  // biome-ignore lint/correctness/useExhaustiveDependencies: startTrial is stable for this mounted return route
  useEffect(() => {
    if (!queue?.intentId || queue.status === 'ENDED') return undefined;
    const timer = window.setInterval(async () => {
      try {
        const response = await fetch(`/api/acquisition/queue/${encodeURIComponent(queue.intentId ?? '')}`, {
          cache: 'no-store',
        });
        if (!response.ok) return;
        const next = ((await response.json()) as { queuedAdmission?: QueuedAdmission }).queuedAdmission;
        if (!next) return;
        if (next.status === 'READY' || next.status === 'ADMITTED') {
          window.clearInterval(timer);
          void startTrial();
          return;
        }
        setQueue(next);
        setStatus(next.plainMessage);
      } catch {
        // The next read asks again; the page keeps what it says.
      }
    }, QUEUE_READ_MS);
    return () => window.clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [queue?.intentId, queue?.status]);

  async function cancelHireCheckout() {
    try {
      const response = await fetch('/api/acquisition/hire-checkout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...props, action: 'cancel' }),
      });
      if (!response.ok) {
        setStatus('Razorpay Checkout closed, but coupon release is unresolved. Do not start another Hire yet.');
      }
    } catch {
      setStatus('Razorpay Checkout closed, but coupon release could not be confirmed. Do not start another Hire yet.');
    }
  }

  async function continueTrial() {
    const response = await fetch('/api/acquisition/continue', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(props),
    });
    const result = (await response.json().catch(() => ({}))) as CheckoutOutcome & {
      code?: string;
      queuedAdmission?: QueuedAdmission | null;
    };
    // WC220-R048: a start that must wait is queued in order, with honest words and no countdown.
    if (response.status === 202) {
      setQueue(result.queuedAdmission ?? null);
      setStatus(
        result.queuedAdmission?.plainMessage ?? 'Your trial start is waiting for room. Nothing was started or charged.'
      );
      setBusy(false);
      setRetryable(true);
      return;
    }
    if (!response.ok || !result.resumePath) {
      throw new AcquisitionResponseError({
        code: result.code,
        status: response.status,
        title: result.title,
      });
    }
    router.replace(result.resumePath);
  }

  async function startTrial() {
    setBusy(true);
    setRetryable(false);
    setRegistrationRequired(false);
    setStatus('Preparing your trial workspace...');
    setQueue(null);
    try {
      await continueTrial();
    } catch (error) {
      const response = error instanceof AcquisitionResponseError ? error.response : null;
      setStatus(plainProblem(response, 'We could not continue yet.'));
      setBusy(false);
      setRegistrationRequired(response?.code === 'REGISTRATION_REQUIRED');
      setRetryable(response?.status === 503);
    }
  }

  async function completeRazorpayPayment(response: RazorpaySuccessResponse) {
    setPendingPayment(response);
    setBusy(true);
    setStatus('Razorpay received the payment. WAOOAW is verifying the signed confirmation...');
    const confirm = () =>
      fetch('/api/acquisition/hire-checkout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...props,
          action: 'confirm',
          razorpayOrderId: response.razorpay_order_id,
          razorpayPaymentId: response.razorpay_payment_id,
          razorpaySignature: response.razorpay_signature,
        }),
      });
    let confirmation = await confirm();
    let outcome = (await confirmation.json().catch(() => ({}))) as CheckoutOutcome;
    // The payment is taken but the Hire has not carried on yet: ask again, the same safe request, a few times.
    for (const waitSeconds of confirmationRetryWaits) {
      if (confirmation.ok || outcome.code !== 'HIRE_COMPLETING') break;
      setStatus(outcome.title ?? 'We are completing your Hire.');
      await new Promise((resolve) => setTimeout(resolve, waitSeconds * 1000));
      confirmation = await confirm();
      outcome = (await confirmation.json().catch(() => ({}))) as CheckoutOutcome;
    }
    if (!confirmation.ok || !outcome.resumePath) {
      setStatus(outcome.title ?? 'Payment confirmation is unresolved. Retry to reconcile the same payment.');
      setBusy(false);
      setRetryable(true);
      return;
    }
    setPendingPayment(null);
    router.replace(outcome.resumePath);
  }

  async function startHireCheckout() {
    setBusy(true);
    setRetryable(false);
    setRegistrationRequired(false);
    setBillingRequired(false);
    setStatus('Opening secure Razorpay Checkout...');
    try {
      const response = await fetch('/api/acquisition/hire-checkout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...props, action: 'start' }),
      });
      const outcome = (await response.json().catch(() => ({}))) as CheckoutOutcome;
      if (!response.ok)
        throw new AcquisitionResponseError({
          code: outcome.code,
          status: response.status,
          title: outcome.title,
        });
      if (outcome.resumePath) {
        router.replace(outcome.resumePath);
        return;
      }
      if (
        outcome.outcome_kind !== 'RAZORPAY_CHECKOUT_REQUIRED' ||
        !outcome.checkout_intent_id ||
        !outcome.provider_order_reference ||
        !outcome.public_checkout_key ||
        !outcome.amount_inr_paise ||
        outcome.currency !== 'INR' ||
        !outcome.merchant_display_name
      ) {
        setStatus(outcome.customer_safe_next_action ?? 'Secure Razorpay Checkout is not available yet.');
        setBusy(false);
        setRetryable(outcome.outcome_kind === 'OUTCOME_UNRESOLVED');
        return;
      }
      await loadRazorpayCheckout();
      const Checkout = window.Razorpay;
      if (!Checkout) throw new Error('Secure Razorpay Checkout could not be loaded.');
      const checkout = new Checkout({
        key: outcome.public_checkout_key,
        amount: outcome.amount_inr_paise,
        currency: outcome.currency,
        name: outcome.merchant_display_name,
        image: razorpayLogoUrl,
        order_id: outcome.provider_order_reference,
        ...(outcome.prefill_email ? { prefill: { email: outcome.prefill_email } } : {}),
        handler: (payment: RazorpaySuccessResponse) => {
          if (
            payment.razorpay_order_id !== outcome.provider_order_reference ||
            !payment.razorpay_payment_id ||
            !payment.razorpay_signature
          ) {
            setStatus('Razorpay returned an invalid payment confirmation. No Hire was started.');
            setBusy(false);
            setRetryable(true);
            return;
          }
          void completeRazorpayPayment(payment);
        },
        modal: {
          ondismiss: () => {
            setStatus('Razorpay Checkout was closed. No Hire was started.');
            setBusy(false);
            setRetryable(false);
            void cancelHireCheckout();
          },
        },
      });
      checkout.on('payment.failed', (failure) => {
        setStatus(failure.error?.description ?? 'Razorpay could not complete the payment. No Hire was started.');
        setBusy(false);
        setRetryable(true);
      });
      checkout.open();
      setStatus('Complete payment in the secure Razorpay window.');
      setBusy(false);
    } catch (error) {
      const response = error instanceof AcquisitionResponseError ? error.response : null;
      setStatus(plainProblem(response, error instanceof Error ? error.message : 'Secure checkout is unavailable.'));
      setBusy(false);
      setRegistrationRequired(response?.code === 'REGISTRATION_REQUIRED');
      setBillingRequired(response?.code === 'BILLING_PROFILE_REQUIRED');
      setRetryable(response?.status === 503 || response?.code === 'FROM_TRIAL_UNREADABLE');
    }
  }

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (props.intent === 'hire') void startHireCheckout();
    else void startTrial();
    // The accepted continuation is immutable for this mounted return route.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const registrationReturnTo = `/marketplace?${new URLSearchParams({
    professionalType: props.professionalType,
    version: props.professionalVersion,
    intent: props.intent,
    disclosureRevision: props.disclosureRevision,
    termsVersion: props.termsVersion,
    idempotencyKey: props.idempotencyKey,
    ...(props.couponCode ? { couponCode: props.couponCode } : {}),
  }).toString()}`;

  return (
    <section className="portal-status" aria-live="polite">
      {busy ? <LoaderCircle aria-hidden="true" className="spin" /> : <CircleAlert aria-hidden="true" />}
      <h2>{props.intent === 'hire' ? 'Secure payment' : 'Starting your trial'}</h2>
      <p>{status}</p>
      {busy ? null : (
        <div className="command-row">
          {registrationRequired ? (
            <Link className="primary-command" href={`/register?returnTo=${encodeURIComponent(registrationReturnTo)}`}>
              Complete registration
            </Link>
          ) : null}
          {billingRequired ? (
            <Link className="primary-command" href="/profile#billing">
              Add billing details
            </Link>
          ) : null}
          {retryable ? (
            <button
              className="primary-command"
              onClick={() =>
                void (props.intent === 'trial'
                  ? startTrial()
                  : pendingPayment
                    ? completeRazorpayPayment(pendingPayment)
                    : startHireCheckout())
              }
              type="button"
            >
              {props.intent === 'trial'
                ? queue
                  ? 'Check again'
                  : 'Retry trial'
                : pendingPayment
                  ? 'Retry payment confirmation'
                  : 'Open Razorpay Checkout'}
            </button>
          ) : null}
          <Link className="text-command" href="/marketplace">
            Cancel
          </Link>
        </div>
      )}
    </section>
  );
}

class AcquisitionResponseError extends Error {
  constructor(readonly response: { code?: string; status: number; title?: string }) {
    super(response.title);
  }
}

const plainProblems: Record<string, string> = {
  IDENTITY_DEPENDENCY_UNAVAILABLE:
    'We could not save your request just now. Nothing was started or charged. Please try again.',
  IDENTITY_VERIFICATION_REQUIRED: 'Please verify your email and mobile number before continuing.',
  IDENTITY_STEP_UP_REQUIRED: 'Please sign in again to confirm it is you, then continue.',
  IDENTITY_ACTION_DENIED: 'This account is not allowed to do that. Please sign in with the account you registered.',
  // WC220-R033: a hire linked to a trial is checked before anything is created or charged.
  HIRING_NOT_OPEN: 'Hiring is not open yet. Nothing was started or charged.',
  FROM_TRIAL_NOT_FOUND: 'We could not find that trial. Nothing was started or charged.',
  FROM_TRIAL_OTHER_PROFESSIONAL: 'That trial was for a different professional. Nothing was started or charged.',
  FROM_TRIAL_ALREADY_CONVERTED: 'That trial has already become a hire. Nothing was started or charged.',
  FROM_TRIAL_RETENTION_ENDED:
    'That trial ended a while ago and what was prepared is no longer kept. Nothing was started or charged.',
  FROM_TRIAL_UNREADABLE: 'We could not check that trial just now. Nothing was started or charged. Please try again.',
};

function plainProblem(response: { code?: string; title?: string } | null, fallback: string) {
  return (response?.code ? plainProblems[response.code] : undefined) ?? response?.title ?? fallback;
}
