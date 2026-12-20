// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import {
  VIEW_AS_LABEL_LIMIT,
  cleanViewAsLabel,
  isRegistrationId,
  viewAsApplies,
  viewAsLabel,
  viewAsMethodAllowed,
  viewAsMinutesLeft,
} from './view-as';

describe('view as customer: the shared rules', () => {
  const base = 'http://localhost:5001';

  it('applies to a signed-in customer call and not to the Founder routes or another host', () => {
    expect(viewAsApplies(`${base}/api/v1/employment/relationships`, base)).toBe(true);
    expect(viewAsApplies(`${base}/api/v1/identity/session`, base)).toBe(true);
    for (const own of ['founder/view-as', 'platform/me/roles', 'operations/customers', 'admin/pricing'])
      expect(viewAsApplies(`${base}/api/v1/${own}`, base)).toBe(false);
    expect(viewAsApplies('https://elsewhere.example/api/v1/employment/relationships', base)).toBe(false);
    expect(viewAsApplies(`${base}/health`, base)).toBe(false);
    expect(viewAsApplies('not a url', base)).toBe(false);
  });

  it('names the customer by first name and one initial with the masked contact, never a raw detail', () => {
    expect(viewAsLabel({ displayName: 'Priya Sharma Rao', maskedEmail: 'p***@example.com' })).toBe(
      'Priya S. · p***@example.com'
    );
    expect(viewAsLabel({ displayName: 'Priya', maskedMobile: '+91 *****1234' })).toBe('Priya · +91 *****1234');
    expect(viewAsLabel({})).toBe('A customer');
  });

  it('cleans a label of control characters and keeps it short', () => {
    expect(cleanViewAsLabel('Priya\u0000\n S.')).toBe('Priya S.');
    expect(cleanViewAsLabel('x'.repeat(500))).toHaveLength(VIEW_AS_LABEL_LIMIT);
  });

  it('allows only a read, accepts only a registration id, and counts the minutes left', () => {
    expect(['GET', 'head'].every(viewAsMethodAllowed)).toBe(true);
    expect(['POST', 'put', 'PATCH', 'DELETE'].some(viewAsMethodAllowed)).toBe(false);
    expect(isRegistrationId('7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11')).toBe(true);
    expect(isRegistrationId('7d5e5d5e')).toBe(false);
    expect(isRegistrationId(undefined)).toBe(false);
    const now = Date.parse('2026-12-20T09:00:00Z');
    expect(viewAsMinutesLeft('2026-12-20T09:14:10Z', now)).toBe(15);
    expect(viewAsMinutesLeft('2026-12-20T08:59:00Z', now)).toBe(0);
    expect(viewAsMinutesLeft('nonsense', now)).toBe(0);
  });
});
