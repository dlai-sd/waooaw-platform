'use client';

// Implements: work-contracts/WC-107-fundamental-customer-journey-integrity.md R009, R010, R012, R017
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { BillingProfileForm } from '@/components/billing/BillingProfileForm';
import { AcquisitionContinuation, type AcquisitionContinuationProps } from './AcquisitionContinuation';
import { TrialStartWithNotice } from './TrialStartWithNotice';

type AcquisitionIntent = 'trial' | 'hire';

export function DisclosureContinuation({
  disclosureRevision,
  initialIntent,
  professionalType,
  professionalVersion,
  termsVersion,
  priceInrPaise,
  packageCode,
  quoteVersion,
  fromTrialId,
  hireUnavailable = false,
  hireUnavailableReason,
  notOpenYet = false,
  registrationRequired = false,
  activeTrial = false,
  trialAvailable,
  trialDurationDays,
  locale,
}: {
  disclosureRevision: string;
  initialIntent?: AcquisitionIntent;
  professionalType: string;
  professionalVersion: string;
  termsVersion: string;
  priceInrPaise?: number;
  packageCode?: string;
  quoteVersion?: string;
  fromTrialId?: string;
  hireUnavailable?: boolean;
  hireUnavailableReason?: 'not-for-sale' | 'temporary';
  notOpenYet?: boolean;
  registrationRequired?: boolean;
  activeTrial?: boolean;
  trialAvailable: boolean;
  trialDurationDays?: number;
  // The owner's language, for the public-observation notice shown before a trial starts.
  locale?: string;
}) {
  const [accepted, setAccepted] = useState(false);
  const [couponCode, setCouponCode] = useState('');
  const [appliedCoupon, setAppliedCoupon] = useState<string | null>(null);
  const [payableInrPaise, setPayableInrPaise] = useState(priceInrPaise ?? 0);
  const [couponStatus, setCouponStatus] = useState<string | null>(null);
  const [checkingCoupon, setCheckingCoupon] = useState(false);
  const [continuation, setContinuation] = useState<AcquisitionContinuationProps | null>(null);
  const [selectedIntent, setSelectedIntent] = useState<AcquisitionIntent | undefined>(initialIntent);
  // A tax invoice cannot be edited once issued, so a Hire is not paid for until its billing name and state are saved.
  const [billingComplete, setBillingComplete] = useState(false);
  const offerIdentity = `${professionalType}\u001f${professionalVersion}\u001f${disclosureRevision}\u001f${termsVersion}`;

  useEffect(() => {
    if (!offerIdentity) return;
    setSelectedIntent(initialIntent);
    setAccepted(false);
    setAppliedCoupon(null);
    setCouponCode('');
    setCouponStatus(null);
    setPayableInrPaise(priceInrPaise ?? 0);
    setContinuation(null);
  }, [initialIntent, offerIdentity, priceInrPaise]);

  function continueWith(intent: AcquisitionIntent) {
    if (!accepted) return;
    if (intent === 'hire' && (hireUnavailable || !billingComplete)) return;
    setContinuation({
      professionalType,
      professionalVersion,
      intent,
      disclosureRevision,
      termsVersion,
      idempotencyKey: crypto.randomUUID(),
      contractAcceptance: 'ACCEPT_EMPLOYMENT_CONTRACT',
      ...(intent === 'hire' && appliedCoupon ? { couponCode: appliedCoupon } : {}),
      ...(intent === 'hire' && packageCode ? { packageCode } : {}),
      ...(intent === 'hire' && quoteVersion ? { quoteVersion } : {}),
      ...(intent === 'hire' && fromTrialId ? { fromTrialId } : {}),
    });
  }

  async function applyCoupon() {
    const normalized = couponCode.trim().toUpperCase();
    if (!normalized) return;
    setCheckingCoupon(true);
    setCouponStatus(null);
    try {
      const response = await fetch('/api/acquisition/hire-preview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          professionalType,
          professionalVersion,
          couponCode: normalized,
          ...(packageCode ? { packageCode } : {}),
        }),
      });
      const result = (await response.json().catch(() => ({}))) as {
        coupon_code?: string;
        payable_inr_paise?: number;
        title?: string;
        detail?: { code?: string };
      };
      if (!response.ok || result.coupon_code !== normalized || typeof result.payable_inr_paise !== 'number') {
        setAppliedCoupon(null);
        setPayableInrPaise(priceInrPaise ?? 0);
        setCouponStatus(
          result.detail?.code === 'COUPON_EXPIRED'
            ? 'That coupon has expired.'
            : result.detail?.code === 'COUPON_USED'
              ? 'That coupon has reached its usage limit.'
              : 'That coupon is not available for this offer.'
        );
        return;
      }
      setAppliedCoupon(normalized);
      setPayableInrPaise(result.payable_inr_paise);
      setCouponStatus(
        `Coupon applied. Amount due now: ${new Intl.NumberFormat('en-IN', {
          style: 'currency',
          currency: 'INR',
        }).format(result.payable_inr_paise / 100)}.`
      );
    } catch {
      setAppliedCoupon(null);
      setPayableInrPaise(priceInrPaise ?? 0);
      setCouponStatus('Coupon validation is unavailable. You can continue without a coupon or try again.');
    } finally {
      setCheckingCoupon(false);
    }
  }

  // WC220-R008: a trial shows the public-observation notice before it starts; a hire has none.
  if (continuation) {
    return continuation.intent === 'trial' ? (
      <TrialStartWithNotice {...continuation} locale={locale} />
    ) : (
      <AcquisitionContinuation {...continuation} />
    );
  }
  // An offer without an experience declaration cannot be assured to the customer, so neither Trial nor Hire is offered.
  if (notOpenYet) {
    return (
      <section className="disclosure-continuation" aria-labelledby="acquisition-not-open-title">
        <h2 id="acquisition-not-open-title">This professional is not open yet.</h2>
        <p>Nothing can be started or charged for this professional right now. Please check back soon.</p>
        <div className="command-row">
          <Link className="text-command" href="/marketplace">
            Back to the marketplace
          </Link>
        </div>
      </section>
    );
  }
  if (registrationRequired) {
    return (
      <section className="disclosure-continuation" aria-labelledby="acquisition-register-title">
        <h2 id="acquisition-register-title">Create your account to continue</h2>
        <p>
          A Trial or Hire needs a registered account with your name, business and a verified WhatsApp number. Nothing is
          charged and nothing starts until you confirm.
        </p>
        <div className="command-row">
          <Link className="primary-command" href={`/register?returnTo=${encodeURIComponent('/marketplace')}`}>
            Complete registration
          </Link>
          <Link className="text-command" href="/marketplace">
            Not now
          </Link>
        </div>
      </section>
    );
  }
  if (!selectedIntent) {
    return (
      <section className="disclosure-continuation" aria-labelledby="acquisition-mode-title">
        <h2 id="acquisition-mode-title">Choose Trial or Hire</h2>
        <p>Select one mode to review its exact Employment Contract and checkout terms.</p>
        <div className="command-row">
          {trialAvailable && activeTrial ? (
            <p className="trial-notice">
              <strong>You already have a Trial</strong>.{' '}
              <Link className="secondary-link" href="/professionals/mine">
                Open My Agents
              </Link>
            </p>
          ) : trialAvailable ? (
            <button className="primary-command" onClick={() => setSelectedIntent('trial')} type="button">
              Review free {trialDurationDays ?? 14}-day Trial
            </button>
          ) : null}
          <button
            className={trialAvailable ? 'secondary-command' : 'primary-command'}
            disabled={hireUnavailable}
            onClick={() => setSelectedIntent('hire')}
            type="button"
          >
            Review Hire
          </button>
          {hireUnavailable ? (
            <p aria-live="polite">
              {hireUnavailableReason === 'temporary'
                ? 'The Hire price cannot be shown right now, so Hire is paused. Nothing is charged. Please try again in a few minutes.'
                : 'Hire is not open for this professional yet because its monthly price has not been set up. Nothing is charged.'}
            </p>
          ) : null}
          <Link className="text-command" href="/marketplace">
            Not now
          </Link>
        </div>
      </section>
    );
  }

  const hireAmount = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
  }).format(payableInrPaise / 100);
  const trialMode = selectedIntent === 'trial';
  const zeroPayableHire = selectedIntent === 'hire' && appliedCoupon !== null && payableInrPaise === 0;
  const contractPath =
    `/employment-contract?professionalType=${encodeURIComponent(professionalType)}` +
    `&version=${encodeURIComponent(professionalVersion)}` +
    `&disclosureRevision=${encodeURIComponent(disclosureRevision)}` +
    `&termsVersion=${encodeURIComponent(termsVersion)}` +
    `&mode=${trialMode ? 'trial' : 'hire'}`;

  return (
    <section className="disclosure-continuation" aria-labelledby="disclosure-decision-title">
      <h2 id="disclosure-decision-title">{trialMode ? 'Free Trial checkout' : 'Hire checkout'}</h2>
      {trialMode ? (
        <div className="identity-status">
          <strong>Free Trial - {trialDurationDays ?? 14} days</strong>
          <span>Amount due now: ₹0.00. The Trial does not convert to paid Hire automatically.</span>
        </div>
      ) : null}
      <label>
        <input checked={accepted} onChange={(event) => setAccepted(event.target.checked)} type="checkbox" />{' '}
        <span>
          I have opened and accept the{' '}
          <Link href={contractPath} target="_blank">
            Employment Contract
          </Link>{' '}
          for this {trialMode ? 'Trial' : 'Hire'} and acknowledge the <Link href="/privacy">Privacy Policy</Link>.
        </span>
      </label>
      <p className="offer-terms-version">Contract version {termsVersion}. Nothing starts until you confirm.</p>
      {trialMode ? (
        <div className="disclosure-coupon">
          <label htmlFor="trial-coupon-code">Coupon code</label>
          <input id="trial-coupon-code" disabled readOnly value="Not applicable during Trial" />
        </div>
      ) : (
        <div className="disclosure-coupon">
          <label htmlFor="disclosure-coupon-code">
            Coupon code <span>(optional)</span>
          </label>
          <div>
            <input
              id="disclosure-coupon-code"
              autoComplete="off"
              placeholder="Enter coupon code"
              onChange={(event) => {
                setCouponCode(event.target.value.toUpperCase());
                setAppliedCoupon(null);
                setPayableInrPaise(priceInrPaise ?? 0);
                setCouponStatus(null);
              }}
              value={couponCode}
            />
            <button disabled={!couponCode.trim() || checkingCoupon} onClick={() => void applyCoupon()} type="button">
              {checkingCoupon ? 'Checking...' : 'Apply'}
            </button>
          </div>
          {couponStatus ? <p aria-live="polite">{couponStatus}</p> : null}
        </div>
      )}
      {selectedIntent === 'hire' ? (
        <fieldset className="checkout-method-preview">
          <legend>Billing details</legend>
          <BillingProfileForm onCompleteChange={setBillingComplete} />
        </fieldset>
      ) : null}
      <fieldset className="checkout-method-preview">
        <legend>{trialMode ? 'Payment' : 'Razorpay payment options'}</legend>
        <p>
          {trialMode
            ? 'Payment is not required during the free Trial.'
            : zeroPayableHire
              ? 'No payment method is required because the payable amount is INR 0.'
              : 'Choose your payment method in secure Razorpay Checkout after confirmation.'}
        </p>
        {trialMode || zeroPayableHire ? null : (
          <div className="command-row" aria-label="Razorpay payment methods">
            {['Credit or debit card', 'UPI', 'Netbanking', 'Wallet'].map((method) => (
              <button disabled key={method} type="button">
                {method}
              </button>
            ))}
          </div>
        )}
      </fieldset>
      <div className="command-row">
        {selectedIntent === 'trial' ? (
          <button className="primary-command" disabled={!accepted} onClick={() => continueWith('trial')} type="button">
            {trialDurationDays ? `Confirm free ${trialDurationDays}-day trial` : 'Confirm free trial'}
          </button>
        ) : null}
        {selectedIntent === 'hire' ? (
          <button
            className="primary-command"
            disabled={!accepted || hireUnavailable || !billingComplete}
            onClick={() => continueWith('hire')}
            type="button"
          >
            {hireUnavailable
              ? 'Hire pricing is unavailable'
              : zeroPayableHire
                ? 'Confirm Hire - no payment required'
                : priceInrPaise !== undefined
                  ? `Continue to Razorpay - ${hireAmount}`
                  : 'Continue to Hire'}
          </button>
        ) : null}
        <Link className="text-command" href="/marketplace">
          Not now
        </Link>
      </div>
      {selectedIntent === 'hire' && !billingComplete ? (
        <p aria-live="polite">Save your billing name and state to continue. Nothing is charged until you do.</p>
      ) : null}
    </section>
  );
}
