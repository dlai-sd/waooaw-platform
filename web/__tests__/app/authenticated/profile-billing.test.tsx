import { render, screen } from '@testing-library/react';
import ProfilePage from '@/app/(application)/profile/page';
import { getCustomerProfile, getIdentitySession, listCustomerLoginMethods } from '@/lib/api/identity';
import { getServerAccessToken } from '@/lib/server-auth';

jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: jest.fn() }));
jest.mock('@/lib/api/identity', () => ({
  getCustomerProfile: jest.fn(),
  getIdentitySession: jest.fn(),
  listCustomerLoginMethods: jest.fn(),
}));
jest.mock('@/lib/api/relationships', () => ({ listEmploymentRelationships: jest.fn() }));
jest.mock('@/components/portal/ProfileEditor', () => ({ ProfileEditor: () => null }));
jest.mock('@/components/portal/WhatsAppAccountLink', () => ({ WhatsAppAccountLink: () => null }));
jest.mock('@/lib/i18n-server', () => ({
  getRequestI18n: async () => ({ locale: 'en', messages: { profile: 'Profile', returnHome: 'Return home' } }),
}));

const originalFetch = global.fetch;
afterEach(() => {
  global.fetch = originalFetch;
});

it('shows the billing details a customer can edit, with the registered name offered until one is saved', async () => {
  global.fetch = jest.fn().mockResolvedValue({
    ok: true,
    status: 200,
    json: async () => ({ schemaVersion: '1.0', profile: null, suggestedName: 'Asha Studio' }),
  });
  jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
  jest.mocked(getIdentitySession).mockResolvedValue({
    kind: 'ready',
    session: { roles: new Set(['MEMBER']), accountReference: 'account-1' } as never,
  });
  jest.mocked(getCustomerProfile).mockResolvedValue({
    displayName: 'Asha Rao',
    organizationDisplayName: 'Asha Studio',
    email: 'asha@example.com',
    emailVerified: true,
    mobileVerified: false,
    activeRole: 'MEMBER',
  } as never);
  jest.mocked(listCustomerLoginMethods).mockResolvedValue({ items: [] } as never);

  render(await ProfilePage());

  expect(screen.getByRole('heading', { name: 'Billing' })).toBeVisible();
  expect(await screen.findByLabelText('Legal name on the invoice')).toHaveValue('Asha Studio');
  expect(screen.queryByText(/projection|WBE|No defaults are inferred/)).not.toBeInTheDocument();
});
