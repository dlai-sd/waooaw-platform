// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003
// Constitutional basis: C-059, C-063, C-101

import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { PUBLIC_NOTICE_VERSION, noticeDigest } from '@/lib/public-notice';
import { DisclosureContinuation } from './DisclosureContinuation';

jest.mock('./AcquisitionContinuation', () => ({
  AcquisitionContinuation: (props: object) => <output data-testid="continuation">{JSON.stringify(props)}</output>,
}));
// The billing form has its own tests; here it only reports whether the saved profile has a name and a state.
const mockProfile = { complete: true };
jest.mock('@/components/billing/BillingProfileForm', () => ({
  BillingProfileForm: ({ onCompleteChange }: { onCompleteChange: (complete: boolean) => void }) => {
    const { useEffect } = jest.requireActual<typeof import('react')>('react');
    useEffect(() => onCompleteChange(mockProfile.complete), [onCompleteChange]);
    return (
      <button type="button" onClick={() => onCompleteChange(true)}>
        Save billing details
      </button>
    );
  },
}));
const originalFetch = global.fetch;

describe('DisclosureContinuation', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockProfile.complete = true;
    Object.defineProperty(crypto, 'randomUUID', {
      configurable: true,
      value: jest.fn(() => '11111111-1111-4111-8111-111111111111'),
    });
  });

  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('requires explicit acceptance and preserves the exact offer binding', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        initialIntent="trial"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        priceInrPaise={249900}
        trialAvailable
        trialDurationDays={14}
      />
    );

    const continueButton = screen.getByRole('button', { name: 'Confirm free 14-day trial' });
    expect(continueButton).toBeDisabled();
    expect(screen.getByRole('link', { name: 'Employment Contract' })).toHaveAttribute(
      'href',
      '/employment-contract?professionalType=DIGITAL_MARKETING_LOCAL_SERVICE&version=1.0.0&disclosureRevision=1.0.0&termsVersion=2026-07-18&mode=trial'
    );
    expect(screen.getByRole('link', { name: 'Privacy Policy' })).toHaveAttribute('href', '/privacy');
    expect(screen.getByLabelText('Coupon code')).toHaveValue('Not applicable during Trial');
    expect(screen.queryByRole('button', { name: 'Credit or debit card' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'UPI' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Continue to hire' })).not.toBeInTheDocument();
    expect(screen.getByRole('checkbox')).toHaveAccessibleName(/the agent reads what is already public/);
    expect(screen.getByRole('checkbox')).toHaveAccessibleName(/posts nothing, sends nothing and spends nothing/);
    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.click(continueButton);

    // WC222-R003: there is no notice screen; the terms checkbox carries the consent and the record goes with the start.
    expect(screen.queryByRole('heading', { name: 'Before I read anything' })).not.toBeInTheDocument();
    expect(JSON.parse(screen.getByTestId('continuation').textContent ?? '{}')).toEqual({
      professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
      professionalVersion: '1.0.0',
      intent: 'trial',
      disclosureRevision: '1.0.0',
      termsVersion: '2026-07-18',
      idempotencyKey: '11111111-1111-4111-8111-111111111111',
      contractAcceptance: 'ACCEPT_EMPLOYMENT_CONTRACT',
      publicNotice: {
        noticeVersion: PUBLIC_NOTICE_VERSION,
        textDigest: noticeDigest('en'),
        language: 'en',
        scope: ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'],
      },
    });
  });

  it('Not now on the Hire review clears the chosen intent and the acceptance (retest of finding 782)', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        initialIntent="hire"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        priceInrPaise={249900}
        trialAvailable
        trialDurationDays={14}
      />
    );
    expect(screen.queryByText('Choose Trial or Hire')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('link', { name: 'Not now' }));

    expect(screen.getByText('Choose Trial or Hire')).toBeInTheDocument();
    expect(screen.queryByTestId('continuation')).not.toBeInTheDocument();
  });

  it('offers a no-state-change path back to Marketplace', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        priceInrPaise={249900}
        trialAvailable
        trialDurationDays={14}
      />
    );

    expect(screen.getByRole('link', { name: 'Not now' })).toHaveAttribute('href', '/marketplace');
    expect(screen.queryByTestId('continuation')).not.toBeInTheDocument();
  });

  it('requires mode selection before showing mode-specific checkout controls', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        priceInrPaise={249900}
        trialAvailable
        trialDurationDays={14}
      />
    );

    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Review free 14-day Trial' }));
    expect(screen.getByLabelText('Coupon code')).toHaveValue('Not applicable during Trial');
    expect(screen.queryByRole('button', { name: 'Credit or debit card' })).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Coupon code (optional)')).not.toBeInTheDocument();
  });

  it('asks an unregistered customer to register before any contract or payment step', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        registrationRequired
        termsVersion="2026-07-18"
        trialAvailable
        trialDurationDays={14}
      />
    );

    expect(screen.getByRole('heading', { name: 'Create your account to continue' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Complete registration' })).toHaveAttribute(
      'href',
      '/register?returnTo=%2Fmarketplace'
    );
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Review free/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Review Hire' })).not.toBeInTheDocument();
  });

  it('withdraws consent and requires fresh consent when the offer contract changes', () => {
    const { rerender } = render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        initialIntent="hire"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        priceInrPaise={249900}
        trialAvailable
        trialDurationDays={14}
      />
    );
    const consent = screen.getByRole('checkbox');
    fireEvent.click(consent);
    expect(screen.getByRole('button', { name: 'Continue to Razorpay - ₹2,499.00' })).toBeEnabled();
    fireEvent.click(consent);
    expect(screen.getByRole('button', { name: 'Continue to Razorpay - ₹2,499.00' })).toBeDisabled();
    expect(screen.queryByTestId('continuation')).not.toBeInTheDocument();

    fireEvent.click(consent);
    rerender(
      <DisclosureContinuation
        disclosureRevision="1.0.1"
        initialIntent="hire"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-19"
        priceInrPaise={249900}
        trialAvailable
        trialDurationDays={14}
      />
    );
    expect(screen.getByRole('checkbox')).not.toBeChecked();
    expect(screen.getByRole('button', { name: 'Continue to Razorpay - ₹2,499.00' })).toBeDisabled();
  });

  it('carries a coupon into Hire only after server validation', async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ coupon_code: 'DEMO100', payable_inr_paise: 0 }),
    });
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        initialIntent="hire"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        priceInrPaise={249900}
        trialAvailable
        trialDurationDays={14}
      />
    );

    fireEvent.change(screen.getByLabelText('Coupon code (optional)'), { target: { value: 'demo100' } });
    fireEvent.click(screen.getByRole('button', { name: 'Apply' }));
    expect(await screen.findByText('Coupon applied. Amount due now: ₹0.00.')).toBeVisible();
    expect(global.fetch).toHaveBeenCalledWith('/api/acquisition/hire-preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
        professionalVersion: '1.0.0',
        couponCode: 'DEMO100',
      }),
    });
    const locationBeforeCommand = window.location.href;
    fireEvent.click(screen.getByRole('checkbox'));
    expect(screen.queryByRole('button', { name: 'Credit or debit card' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Confirm Hire - no payment required' }));

    await waitFor(() => expect(screen.getByTestId('continuation')).toBeVisible());
    expect(window.location.href).toBe(locationBeforeCommand);
    expect(JSON.parse(screen.getByTestId('continuation').textContent ?? '{}')).toEqual(
      expect.objectContaining({
        couponCode: 'DEMO100',
        contractAcceptance: 'ACCEPT_EMPLOYMENT_CONTRACT',
        intent: 'hire',
      })
    );
  });

  it.each([
    ['COUPON_EXPIRED', 'That coupon has expired.'],
    ['COUPON_USED', 'That coupon has reached its usage limit.'],
    ['COUPON_NOT_APPLICABLE', 'That coupon is not available for this offer.'],
  ])('rejects %s without changing the exact Hire amount', async (code, message) => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: false,
      json: async () => ({ detail: { code } }),
    });
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        initialIntent="hire"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        priceInrPaise={249900}
        trialAvailable
        trialDurationDays={14}
      />
    );

    fireEvent.change(screen.getByLabelText('Coupon code (optional)'), { target: { value: 'invalid' } });
    fireEvent.click(screen.getByRole('button', { name: 'Apply' }));

    expect(await screen.findByText(message)).toBeVisible();
    expect(screen.getByRole('button', { name: 'Continue to Razorpay - ₹2,499.00' })).toBeDisabled();
  });

  it('does not open Razorpay until the billing name and state are saved, and never asks for them on a Trial', () => {
    mockProfile.complete = false;
    const props = {
      disclosureRevision: '1.0.0',
      priceInrPaise: 354000,
      professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
      professionalVersion: '1.0.0',
      termsVersion: '2026-07-18',
      trialAvailable: true,
    };
    const { unmount } = render(<DisclosureContinuation {...props} initialIntent="hire" />);

    fireEvent.click(screen.getByRole('checkbox'));
    const pay = screen.getByRole('button', { name: 'Continue to Razorpay - ₹3,540.00' });
    expect(pay).toBeDisabled();
    expect(screen.getByText(/Save your billing name and state to continue/)).toBeVisible();
    fireEvent.click(pay);
    expect(screen.queryByTestId('continuation')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Save billing details' }));
    expect(pay).toBeEnabled();
    expect(screen.queryByText(/Save your billing name and state to continue/)).not.toBeInTheDocument();
    fireEvent.click(pay);
    expect(screen.getByTestId('continuation')).toBeInTheDocument();
    unmount();

    render(<DisclosureContinuation {...props} initialIntent="trial" />);
    expect(screen.queryByRole('button', { name: 'Save billing details' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('checkbox'));
    expect(screen.getByRole('button', { name: 'Confirm free trial' })).toBeEnabled();
  });

  it('carries the server-resolved package and quote version, and nothing it could price with, into a Hire', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        initialIntent="hire"
        packageCode="STARTER"
        priceInrPaise={354000}
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        quoteVersion={'e'.repeat(64)}
        termsVersion="2026-07-18"
        trialAvailable
      />
    );

    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: 'Continue to Razorpay - ₹3,540.00' }));

    const continuation = JSON.parse(screen.getByTestId('continuation').textContent ?? '{}');
    expect(continuation).toMatchObject({ intent: 'hire', packageCode: 'STARTER', quoteVersion: 'e'.repeat(64) });
    expect(Object.keys(continuation)).not.toEqual(expect.arrayContaining(['priceInrPaise']));
  });

  it('previews a coupon against the same package it will charge', async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ coupon_code: 'GOODWILL', payable_inr_paise: 300000 }),
    });
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        initialIntent="hire"
        packageCode="STARTER"
        priceInrPaise={354000}
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        quoteVersion={'e'.repeat(64)}
        termsVersion="2026-07-18"
        trialAvailable
      />
    );

    fireEvent.change(screen.getByLabelText('Coupon code (optional)'), { target: { value: 'goodwill' } });
    fireEvent.click(screen.getByRole('button', { name: 'Apply' }));

    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Continue to Razorpay - ₹3,000.00' })).toBeInTheDocument()
    );
    expect(JSON.parse(String(jest.mocked(global.fetch).mock.calls[0][1]?.body))).toEqual({
      professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
      professionalVersion: '1.0.0',
      couponCode: 'GOODWILL',
      packageCode: 'STARTER',
    });
  });

  it('replaces the Trial button with a notice and a My Agents link when a Trial is already running', () => {
    render(
      <DisclosureContinuation
        activeTrial
        disclosureRevision="1.0.0"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        trialAvailable
        trialDurationDays={14}
      />
    );

    expect(screen.getByText('You already have a Trial')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Open My Agents' })).toHaveAttribute('href', '/professionals/mine');
    expect(screen.queryByRole('button', { name: 'Review free 14-day Trial' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Review Hire' })).toBeEnabled();
  });

  it('offers no way to hire or charge when the Hire price is unavailable, and keeps the Trial', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        hireUnavailable
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        trialAvailable
        trialDurationDays={14}
      />
    );

    expect(screen.getByRole('button', { name: 'Review Hire' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Review free 14-day Trial' })).toBeEnabled();
    expect(screen.getByText(/monthly price has not been set up/)).toBeVisible();
  });

  it('says the price is only temporarily unavailable when the quote could not be fetched', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        hireUnavailable
        hireUnavailableReason="temporary"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        trialAvailable
      />
    );

    expect(screen.getByText(/cannot be shown right now/)).toBeVisible();
    expect(screen.queryByText(/has not been set up/)).not.toBeInTheDocument();
  });

  it('never continues a Hire when its price is unavailable, even if reached directly', () => {
    render(
      <DisclosureContinuation
        disclosureRevision="1.0.0"
        hireUnavailable
        initialIntent="hire"
        professionalType="DIGITAL_MARKETING_LOCAL_SERVICE"
        professionalVersion="1.0.0"
        termsVersion="2026-07-18"
        trialAvailable
      />
    );

    fireEvent.click(screen.getByRole('checkbox'));
    expect(screen.getByRole('button', { name: 'Hire pricing is unavailable' })).toBeDisabled();
    expect(screen.queryByTestId('continuation')).not.toBeInTheDocument();
  });
});
