// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-059, C-063, C-101

import { render, screen } from '@testing-library/react';
import BillingPage from '@/app/(application)/billing/page';
import { overview } from '@/components/billing/billing-test-data';
import { getBillingOverview } from '@/lib/api/billing';
import { getServerAccessToken } from '@/lib/server-auth';

jest.mock('next/navigation', () => ({
  redirect: (target: string) => {
    throw new Error(`redirect:${target}`);
  },
  useRouter: () => ({ refresh: jest.fn() }),
}));
jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: jest.fn() }));
jest.mock('@/lib/api/billing', () => ({ getBillingOverview: jest.fn() }));
jest.mock('@/lib/i18n-server', () => ({
  getRequestI18n: jest.fn().mockResolvedValue({ locale: 'en', messages: {} }),
}));

describe('Billing page', () => {
  beforeEach(() => jest.clearAllMocks());

  it('sends a visitor without a session to sign in before reading billing', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue(undefined);

    await expect(BillingPage()).rejects.toThrow('redirect:/login');
    expect(getBillingOverview).not.toHaveBeenCalled();
  });

  it("shows the signed-in customer's plan, price and invoices, read with their own token", async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('customer-token');
    jest.mocked(getBillingOverview).mockResolvedValue({ kind: 'ok', overview: overview() });

    render(await BillingPage());

    expect(getBillingOverview).toHaveBeenCalledWith('customer-token');
    expect(screen.getByRole('heading', { name: 'Billing', level: 1 })).toBeVisible();
    expect(screen.getAllByText('₹599.00')[0].closest('p')).toHaveTextContent('₹599.00 a month, GST included');
    expect(screen.getByRole('link', { name: 'Open WAOOAW/2026-27/000042' })).toBeVisible();
    expect(screen.queryByText('Billing is not available yet')).not.toBeInTheDocument();
  });

  it('says an unregistered customer must finish registration, with the link', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('customer-token');
    jest.mocked(getBillingOverview).mockResolvedValue({ kind: 'registration-required' });

    render(await BillingPage());

    expect(screen.getByRole('heading', { name: 'Finish registration to see billing' })).toBeVisible();
    expect(screen.queryByText('Billing is not available right now')).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Finish registration' })).toHaveAttribute(
      'href',
      '/register?returnTo=%2Fbilling'
    );
  });

  it('says plainly that billing could not be reached and that nothing changed, instead of a blank page', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('customer-token');
    jest.mocked(getBillingOverview).mockResolvedValue({ kind: 'unavailable' });

    render(await BillingPage());

    expect(screen.getByRole('heading', { name: 'Billing is not available right now' })).toBeVisible();
    expect(screen.getByText(/Nothing has been charged or changed/)).toBeVisible();
    expect(screen.getByRole('link', { name: 'Try again' })).toHaveAttribute('href', '/billing');
  });
});
