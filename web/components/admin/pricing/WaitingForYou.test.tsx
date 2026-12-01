// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R010
// Constitutional basis: C-023, C-059, C-063, C-088

import { render, screen, within } from '@testing-library/react';
import type { FounderAlert } from '@/lib/api/founder';
import { WaitingForYou, waitingAge, waitingItems } from './WaitingForYou';

const rate = '11111111-1111-4111-8111-111111111111';
const pack = '22222222-2222-4222-8222-222222222222';
const coupon = '33333333-3333-4333-8333-333333333333';
const now = new Date('2026-12-01T12:00:00Z');

const alert = (overrides: Partial<FounderAlert>): FounderAlert => ({
  code: 'FOUNDER_PRICING_AWAITING_AUTHORIZATION_0123456789ABCDEF',
  kind: 'PRICING_AWAITING_AUTHORIZATION',
  eventKey: 'k',
  summary: 'Waiting.',
  actionPath: `/admin/pricing/rates?authorize=${rate}`,
  occurredAt: '2026-12-01T11:00:00Z',
  raisedAt: '2026-12-01T11:00:01Z',
  newlyRaised: false,
  acknowledged: false,
  ...overrides,
});

test('each submitted rate, package and coupon is listed longest wait first with its age and a link that opens the Authorize dialog', () => {
  render(
    <WaitingForYou
      alerts={[
        alert({
          code: 'R',
          summary: 'The rate whatsapp (version 3) is waiting for you to authorize it.',
          occurredAt: '2026-12-01T11:30:00Z',
        }),
        alert({
          code: 'P',
          summary: 'The package Starter (version 1) is waiting for you to authorize it.',
          actionPath: `/admin/pricing/packages/${pack}?tab=review&authorize=1`,
          occurredAt: '2026-11-28T12:00:00Z',
        }),
        alert({
          code: 'C',
          summary: 'The coupon WELCOME10 (version 1) is waiting for you to authorize it.',
          actionPath: `/admin/pricing/coupons?authorize=${coupon}`,
          occurredAt: '2026-12-01T09:00:00Z',
        }),
        alert({ code: 'M', kind: 'PAYMENT_FAILED', actionPath: '/admin/sales', summary: 'Payment failed.' }),
      ]}
      now={now}
    />
  );

  expect(screen.getByRole('heading', { name: 'Waiting for you (3)' })).toBeInTheDocument();
  const items = screen.getAllByRole('listitem');
  expect(items).toHaveLength(3);
  expect(items[0]).toHaveTextContent('Package');
  expect(items[0]).toHaveTextContent('Waiting 3 days');
  expect(within(items[0]).getByRole('link', { name: 'Review and authorize' })).toHaveAttribute(
    'href',
    `/admin/pricing/packages/${pack}?tab=review&authorize=1`
  );
  expect(items[1]).toHaveTextContent('Coupon');
  expect(items[1]).toHaveTextContent('Waiting 3 hours');
  expect(within(items[1]).getByRole('link')).toHaveAttribute('href', `/admin/pricing/coupons?authorize=${coupon}`);
  expect(items[2]).toHaveTextContent('Rate');
  expect(items[2]).toHaveTextContent('Waiting 30 minutes');
  expect(within(items[2]).getByRole('link')).toHaveAttribute('href', `/admin/pricing/rates?authorize=${rate}`);
});

test('nothing waiting, an unreadable feed and a link that is not a pricing page are each said plainly', () => {
  const { rerender } = render(<WaitingForYou alerts={[]} now={now} />);
  expect(screen.getByText('Nothing is waiting for your authorization.')).toBeInTheDocument();

  rerender(<WaitingForYou alerts={null} now={now} />);
  expect(screen.getByRole('status')).toHaveTextContent('could not be read just now');

  expect(waitingItems([alert({ actionPath: 'https://elsewhere.example/admin/pricing/rates' })])).toEqual([]);
});

test('the age is whole minutes, hours or days since the version was submitted', () => {
  expect(waitingAge('2026-12-01T11:59:40Z', now)).toBe('Waiting less than a minute');
  expect(waitingAge('2026-12-01T11:59:00Z', now)).toBe('Waiting 1 minute');
  expect(waitingAge('2026-11-30T11:00:00Z', now)).toBe('Waiting 1 day');
  expect(waitingAge(null, now)).toBe('Waiting time not recorded');
});
