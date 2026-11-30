'use client';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R005
// Constitutional basis: C-023, C-049, C-059, C-063

import { useRouter } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import type { RenewalOrder } from '@/lib/api/billing-types';
import { rupees } from '@/lib/api/billing-format';
import styles from './billing.module.css';

interface RazorpaySuccess {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}

interface RazorpayCheckout {
  on(event: 'payment.failed', handler: () => void): void;
  open(): void;
}

interface CheckoutHost {
  Razorpay?: new (options: Record<string, unknown>) => RazorpayCheckout;
}

const checkoutHost = () => window as unknown as CheckoutHost;

const scriptId = 'razorpay-checkout-script';
const POLL_MILLISECONDS = 4000;
const POLL_LIMIT = 15;

async function loadCheckout(): Promise<void> {
  if (checkoutHost().Razorpay) return;
  await new Promise<void>((resolve, reject) => {
    const existing = document.getElementById(scriptId) as HTMLScriptElement | null;
    const script = existing ?? document.createElement('script');
    script.addEventListener('load', () => resolve(), { once: true });
    script.addEventListener('error', () => reject(new Error('Secure checkout could not be loaded.')), { once: true });
    if (!existing) {
      script.id = scriptId;
      script.src = 'https://checkout.razorpay.com/v1/checkout.js';
      script.async = true;
      document.head.appendChild(script);
    }
  });
  if (!checkoutHost().Razorpay) throw new Error('Secure checkout could not be loaded.');
}

/** Pays the renewal's open order. Billing completes the renewal when the provider reports the payment. */
export function PayRenewalButton({ order, planName }: { order: RenewalOrder; planName: string }) {
  const router = useRouter();
  const [status, setStatus] = useState<'idle' | 'opening' | 'confirming'>('idle');
  const [message, setMessage] = useState<string | null>(null);
  const polls = useRef(0);

  useEffect(() => {
    if (status !== 'confirming') return;
    const timer = setInterval(() => {
      polls.current += 1;
      router.refresh();
      if (polls.current >= POLL_LIMIT) {
        clearInterval(timer);
        setMessage('We are still confirming your payment. You do not need to pay again. Please check back shortly.');
      }
    }, POLL_MILLISECONDS);
    return () => clearInterval(timer);
  }, [status, router]);

  async function pay() {
    setMessage(null);
    setStatus('opening');
    try {
      await loadCheckout();
      const Checkout = checkoutHost().Razorpay;
      if (!Checkout) throw new Error('Secure checkout could not be loaded.');
      const checkout = new Checkout({
        key: order.checkoutKey,
        order_id: order.orderId,
        amount: order.amountPaise,
        currency: order.currency,
        name: 'WAOOAW',
        description: `Renewal of ${planName}`,
        handler: (payment: RazorpaySuccess) => {
          if (payment.razorpay_order_id !== order.orderId) {
            setStatus('idle');
            setMessage('The payment confirmation did not match this renewal. Nothing was changed. Please try again.');
            return;
          }
          polls.current = 0;
          setStatus('confirming');
        },
        modal: { ondismiss: () => setStatus((current) => (current === 'confirming' ? current : 'idle')) },
      });
      checkout.on('payment.failed', () => {
        setStatus('idle');
        setMessage('The payment did not go through, and you were not charged twice. You can try again.');
      });
      checkout.open();
    } catch {
      setStatus('idle');
      setMessage('Secure payment could not be opened. Nothing was charged. Please try again.');
    }
  }

  if (!order.checkoutKey)
    return <output>Online payment is not switched on yet, so there is nothing to pay here today.</output>;
  return (
    <>
      <button disabled={status !== 'idle'} onClick={pay} type="button" data-primary="true">
        {status === 'confirming' ? 'Confirming your payment...' : `Pay renewal ${rupees(order.amountPaise)}`}
      </button>
      {status === 'confirming' ? (
        <output className={styles.muted}>
          We received your payment and are confirming it. This page updates by itself. You do not need to pay again.
        </output>
      ) : null}
      {message ? <p role="alert">{message}</p> : null}
    </>
  );
}
