'use client';

// Implements: work-contracts/WC-107-fundamental-customer-journey-integrity.md R009, R010, R012, R017
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003, WC222-R005
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Constitutional basis: C-059, C-063, C-101

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { BillingProfileForm } from '@/components/billing/BillingProfileForm';
import { fillPage, pageCopy } from '@/lib/page-i18n';
import { noticeLanguage, publicNoticeText } from '@/lib/public-notice';
import { AcquisitionContinuation, type AcquisitionContinuationProps } from './AcquisitionContinuation';
import { TrialStart } from './TrialStart';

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
  // The owner's language, for the words of the checkout and of the terms checkbox, which carries the public-pages consent.
  locale?: string;
}) {
  const copy = pageCopy(locale);
  const terms = publicNoticeText(noticeLanguage(locale));
  const consentWords = [terms.lead, ...terms.items, terms.foot].join(' ');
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

  // Not now returns to neutral browsing even when the link points at the page already open, where a plain link would keep this state.
  function backToBrowsing() {
    setSelectedIntent(undefined);
    setAccepted(false);
    setContinuation(null);
  }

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
            ? copy.checkoutCouponExpired
            : result.detail?.code === 'COUPON_USED'
              ? copy.checkoutCouponUsed
              : copy.checkoutCouponNo
        );
        return;
      }
      setAppliedCoupon(normalized);
      setPayableInrPaise(result.payable_inr_paise);
      setCouponStatus(
        fillPage(copy.checkoutCouponApplied, {
          amount: new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: 'INR',
          }).format(result.payable_inr_paise / 100),
        })
      );
    } catch {
      setAppliedCoupon(null);
      setPayableInrPaise(priceInrPaise ?? 0);
      setCouponStatus(copy.checkoutCouponUnavailable);
    } finally {
      setCheckingCoupon(false);
    }
  }

  // The trial start carries the consent record of the terms checkbox; a hire has none.
  if (continuation) {
    return continuation.intent === 'trial' ? (
      <TrialStart {...continuation} locale={locale} />
    ) : (
      <AcquisitionContinuation {...continuation} />
    );
  }
  // An offer without an experience declaration cannot be assured to the customer, so neither Trial nor Hire is offered.
  if (notOpenYet) {
    return (
      <section className="disclosure-continuation" aria-labelledby="acquisition-not-open-title">
        <h2 id="acquisition-not-open-title">{copy.checkoutNotOpenTitle}</h2>
        <p>{copy.checkoutNotOpenBody}</p>
        <div className="command-row">
          <Link className="text-command" href="/marketplace">
            {copy.checkoutBackToMarketplace}
          </Link>
        </div>
      </section>
    );
  }
  if (registrationRequired) {
    return (
      <section className="disclosure-continuation" aria-labelledby="acquisition-register-title">
        <h2 id="acquisition-register-title">{copy.checkoutRegisterTitle}</h2>
        <p>{copy.checkoutRegisterBody}</p>
        <div className="command-row">
          <Link className="primary-command" href={`/register?returnTo=${encodeURIComponent('/marketplace')}`}>
            {copy.checkoutRegisterAction}
          </Link>
          <Link className="text-command" href="/marketplace">
            {copy.checkoutNotNow}
          </Link>
        </div>
      </section>
    );
  }
  if (!selectedIntent) {
    return (
      <section className="disclosure-continuation" aria-labelledby="acquisition-mode-title">
        <h2 id="acquisition-mode-title">{copy.checkoutChooseTitle}</h2>
        <p>{copy.checkoutChooseBody}</p>
        <div className="command-row">
          {trialAvailable && activeTrial ? (
            <p className="trial-notice">
              <strong>{copy.checkoutHaveTrial}</strong>.{' '}
              <Link className="secondary-link" href="/professionals/mine">
                {copy.checkoutOpenMyAgents}
              </Link>
            </p>
          ) : trialAvailable ? (
            <button className="primary-command" onClick={() => setSelectedIntent('trial')} type="button">
              {fillPage(copy.checkoutReviewTrial, { days: trialDurationDays ?? 14 })}
            </button>
          ) : null}
          <button
            className={trialAvailable ? 'secondary-command' : 'primary-command'}
            disabled={hireUnavailable}
            onClick={() => setSelectedIntent('hire')}
            type="button"
          >
            {copy.checkoutReviewHire}
          </button>
          {hireUnavailable ? (
            <p aria-live="polite">
              {hireUnavailableReason === 'temporary' ? copy.checkoutHireTemporary : copy.checkoutHireNotSet}
            </p>
          ) : null}
          <Link className="text-command" href="/marketplace">
            {copy.checkoutNotNow}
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
      <h2 id="disclosure-decision-title">{trialMode ? copy.checkoutTrialTitle : copy.checkoutHireTitle}</h2>
      {trialMode ? (
        <div className="identity-status">
          <strong>{fillPage(copy.checkoutTrialDays, { days: trialDurationDays ?? 14 })}</strong>
          <span>{copy.checkoutTrialZero}</span>
        </div>
      ) : null}
      <label>
        <input checked={accepted} onChange={(event) => setAccepted(event.target.checked)} type="checkbox" />{' '}
        <span>
          {trialMode ? terms.terms.beforeTrial : terms.terms.beforeHire}{' '}
          <Link href={contractPath} target="_blank">
            {terms.terms.contract}
          </Link>{' '}
          {trialMode ? terms.terms.betweenTrial : terms.terms.betweenHire}{' '}
          <Link href="/privacy">{terms.terms.privacy}</Link>
          {terms.terms.end} <span data-public-pages-consent>{consentWords}</span>
        </span>
      </label>
      <p className="offer-terms-version">{fillPage(copy.checkoutContractVersion, { version: termsVersion })}</p>
      {trialMode ? (
        <div className="disclosure-coupon">
          <label htmlFor="trial-coupon-code">{copy.checkoutCouponLabel}</label>
          <input id="trial-coupon-code" disabled readOnly value={copy.checkoutCouponTrial} />
        </div>
      ) : (
        <div className="disclosure-coupon">
          <label htmlFor="disclosure-coupon-code">
            {copy.checkoutCouponLabel} <span>{copy.checkoutOptional}</span>
          </label>
          <div>
            <input
              id="disclosure-coupon-code"
              autoComplete="off"
              placeholder={copy.checkoutCouponPlaceholder}
              onChange={(event) => {
                setCouponCode(event.target.value.toUpperCase());
                setAppliedCoupon(null);
                setPayableInrPaise(priceInrPaise ?? 0);
                setCouponStatus(null);
              }}
              value={couponCode}
            />
            <button disabled={!couponCode.trim() || checkingCoupon} onClick={() => void applyCoupon()} type="button">
              {checkingCoupon ? copy.checkoutChecking : copy.checkoutApply}
            </button>
          </div>
          {couponStatus ? <p aria-live="polite">{couponStatus}</p> : null}
        </div>
      )}
      {selectedIntent === 'hire' ? (
        <fieldset className="checkout-method-preview">
          <legend>{copy.checkoutBilling}</legend>
          <BillingProfileForm onCompleteChange={setBillingComplete} />
        </fieldset>
      ) : null}
      <fieldset className="checkout-method-preview">
        <legend>{trialMode ? copy.checkoutPayment : copy.checkoutRazorpayOptions}</legend>
        <p>
          {trialMode
            ? copy.checkoutNoPaymentTrial
            : zeroPayableHire
              ? copy.checkoutZeroPayable
              : copy.checkoutChooseMethod}
        </p>
        {trialMode || zeroPayableHire ? null : (
          <div className="command-row" aria-label={copy.checkoutMethodsLabel}>
            {[copy.checkoutMethodCard, 'UPI', copy.checkoutMethodNetbanking, copy.checkoutMethodWallet].map(
              (method) => (
                <button disabled key={method} type="button">
                  {method}
                </button>
              )
            )}
          </div>
        )}
      </fieldset>
      <div className="command-row">
        {selectedIntent === 'trial' ? (
          <button className="primary-command" disabled={!accepted} onClick={() => continueWith('trial')} type="button">
            {trialDurationDays
              ? fillPage(copy.checkoutConfirmTrialDays, { days: trialDurationDays })
              : copy.checkoutConfirmTrial}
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
              ? copy.checkoutHirePricingUnavailable
              : zeroPayableHire
                ? copy.checkoutConfirmHireZero
                : priceInrPaise !== undefined
                  ? fillPage(copy.checkoutContinueRazorpay, { amount: hireAmount })
                  : copy.checkoutContinueHire}
          </button>
        ) : null}
        <Link className="text-command" href="/marketplace" onClick={backToBrowsing}>
          {copy.checkoutNotNow}
        </Link>
      </div>
      {selectedIntent === 'hire' && !billingComplete ? <p aria-live="polite">{copy.checkoutSaveBilling}</p> : null}
    </section>
  );
}
