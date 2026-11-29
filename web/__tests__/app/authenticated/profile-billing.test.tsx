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

it('tells a customer in plain words that billing details are still to come', async () => {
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

  expect(screen.getByText('Billing details will appear here once your billing is set up.')).toBeVisible();
  expect(screen.queryByText(/projection|WBE|No defaults are inferred/)).not.toBeInTheDocument();
});
