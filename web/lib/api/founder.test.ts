// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R012, WC186-R013
// Constitutional basis: C-023, C-049, C-059, C-063

import { alertTarget, founderAlertSignalTarget, founderProblemText, isStepUpProblem } from './founder';

test('an alert target stays inside the Founder screens, whatever the Business Platform sent', () => {
  expect(alertTarget({ kind: 'PAYMENT_FAILED', actionPath: '/admin/sales' })).toBe('/admin/sales');
  expect(
    alertTarget({ kind: 'RENEWAL_IN_GRACE', actionPath: '/admin/sales/22222222-2222-4222-8222-222222222222' })
  ).toBe('/admin/sales/22222222-2222-4222-8222-222222222222');
  expect(alertTarget({ kind: 'REFUND_REQUESTED', actionPath: 'https://elsewhere.example/' })).toBe('/admin/money');
  expect(alertTarget({ kind: 'PAYMENT_FAILED', actionPath: '//elsewhere.example' })).toBe('/admin/sales');
  expect(alertTarget({ kind: 'DISCREPANCY_OPEN', actionPath: '/admin/sales/not-an-id' })).toBe('/admin/money');
});

test('the operations list opens a Founder money alert on the screen that deals with it and leaves other signals alone', () => {
  expect(founderAlertSignalTarget('FOUNDER_PRICING_AWAITING_AUTHORIZATION_0123456789ABCDEF')).toBe('/admin/pricing');
  expect(founderAlertSignalTarget('FOUNDER_PAYMENT_FAILED_0123456789ABCDEF')).toBe('/admin/sales');
  expect(founderAlertSignalTarget('FOUNDER_RENEWAL_IN_GRACE_0123456789ABCDEF')).toBe('/admin/sales');
  expect(founderAlertSignalTarget('FOUNDER_REFUND_REQUESTED_0123456789ABCDEF')).toBe('/admin/money');
  expect(founderAlertSignalTarget('FOUNDER_DISCREPANCY_OPEN_0123456789ABCDEF')).toBe('/admin/money');
  expect(founderAlertSignalTarget('DEAD_LETTER_AGE_BREACH')).toBeNull();
  expect(founderAlertSignalTarget('FOUNDER_PAYMENT_FAILED_xyz')).toBeNull();
});

test('a step-up refusal is recognised from either owner and every problem is said in words', () => {
  expect(isStepUpProblem({ code: 'FOUNDER_STEP_UP_REQUIRED' })).toBe(true);
  expect(isStepUpProblem({ code: 'MONEY_GATE_STEP_UP_REQUIRED' })).toBe(true);
  expect(isStepUpProblem({ code: 'MONEY_GATE_NOT_PRODUCTION' })).toBe(false);
  expect(founderProblemText({ code: 'FOUNDER_FORBIDDEN' })).toBe('Only the Founder may do this.');
  expect(founderProblemText({ code: 'SOMETHING_NEW' })).toContain('unavailable');
  expect(founderProblemText({})).toContain('Try again shortly');
});
