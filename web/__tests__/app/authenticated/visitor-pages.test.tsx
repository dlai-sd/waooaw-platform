import { render, screen } from '@testing-library/react';
import AlertsPage from '@/app/(application)/alerts/page';
import ProfilePage from '@/app/(application)/profile/page';
import SettingsPage from '@/app/(application)/settings/page';
import { getIdentitySession } from '@/lib/api/identity';
import { listCustomerAlerts } from '@/lib/api/notifications';
import { noPlatformAccess } from '@/lib/platform-access';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { getServerAccessToken } from '@/lib/server-auth';

jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: jest.fn() }));
jest.mock('@/lib/platform-access-server', () => ({ resolvePlatformAccess: jest.fn() }));
jest.mock('@/lib/api/identity', () => ({
  getCustomerProfile: jest.fn(),
  getCustomerSettings: jest.fn(),
  getIdentitySession: jest.fn(),
  listCustomerLoginMethods: jest.fn(),
}));
jest.mock('@/lib/api/notifications', () => ({ listCustomerAlerts: jest.fn() }));
jest.mock('@/lib/skin-server', () => ({
  getRequestAppearance: async () => ({ skin: 'pulse', palette: {}, theme: 'dark', style: {} }),
}));
jest.mock('@/lib/i18n-server', () => ({
  getRequestI18n: async () => ({ locale: 'en', messages: { returnHome: 'Return home' } }),
}));

beforeEach(() => {
  jest.clearAllMocks();
  jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
  jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'registration-required' });
  jest.mocked(resolvePlatformAccess).mockResolvedValue({ ...noPlatformAccess });
});

it('tells a staff sign-in that it has no customer settings, without a marketplace step', async () => {
  jest.mocked(resolvePlatformAccess).mockResolvedValue({ ...noPlatformAccess, administrator: true });

  render(await SettingsPage());

  expect(screen.getByRole('heading', { name: 'Staff account' })).toBeVisible();
  expect(screen.getByRole('link', { name: 'Go to home' })).toHaveAttribute('href', '/home');
  expect(screen.queryByRole('link', { name: 'Browse Marketplace' })).not.toBeInTheDocument();
});

it.each([
  ['Alerts', AlertsPage, 'No alerts yet'],
  ['Profile', ProfilePage, 'Your customer profile is ready to begin'],
  ['Settings', SettingsPage, 'Customer settings will appear here'],
] as const)('keeps %s available to an authenticated visitor', async (_name, Page, heading) => {
  render(await Page());

  expect(screen.getByRole('heading', { name: heading })).toBeVisible();
  expect(screen.getByRole('link', { name: 'Browse Marketplace' })).toHaveAttribute('href', '/marketplace');
});

it('does not read alerts when identity returns an action denial', async () => {
  jest.mocked(getIdentitySession).mockResolvedValue({
    kind: 'forbidden',
    code: 'IDENTITY_ACTION_DENIED',
    correlationId: 'd8f914cf-f258-46f3-a41a-e345d489862a',
  });

  render(await AlertsPage());

  expect(screen.getByRole('heading', { name: 'Alerts unavailable' })).toBeVisible();
  expect(listCustomerAlerts).not.toHaveBeenCalled();
});
