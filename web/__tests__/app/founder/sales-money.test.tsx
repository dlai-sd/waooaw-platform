// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-07
// Constitutional basis: C-059 (Implementation Traceability)

import MoneyRedirectPage from '@/app/(application)/admin/money/page';
import SalesRedirectPage from '@/app/(application)/admin/sales/page';
import { SalesAndMoneyFrame } from '@/components/admin/money/SalesAndMoneyFrame';
import { normalizeOidcCallback } from '@/lib/oidc-transaction';
import { render, screen, within } from '@testing-library/react';
import { redirect } from 'next/navigation';

jest.mock('next/navigation', () => ({ redirect: jest.fn() }));

beforeEach(() => {
  jest.clearAllMocks();
  jest.mocked(redirect).mockImplementation(() => {
    throw new Error('NEXT_REDIRECT');
  });
});

describe('Sales and money are one page with two tabs', () => {
  it('keeps both old addresses working by sending them to the new page', () => {
    expect(() => SalesRedirectPage()).toThrow('NEXT_REDIRECT');
    expect(redirect).toHaveBeenLastCalledWith('/admin/sales-and-money');
    expect(() => MoneyRedirectPage()).toThrow('NEXT_REDIRECT');
    expect(redirect).toHaveBeenLastCalledWith('/admin/sales-and-money/money');
  });

  it('has a Sales and a Money tab and no Packages or Operations tab, which are menu entries and Pricing tabs', () => {
    render(
      <SalesAndMoneyFrame current="money" intro="Money.">
        <p>content</p>
      </SalesAndMoneyFrame>
    );

    expect(screen.getByRole('heading', { level: 1, name: 'Sales and money' })).toBeInTheDocument();
    const tabs = within(screen.getByRole('navigation', { name: 'Sales and money sections' }));
    expect(tabs.getAllByRole('link').map((link) => link.getAttribute('href'))).toEqual([
      '/admin/sales-and-money',
      '/admin/sales-and-money/money',
    ]);
    expect(tabs.getByRole('link', { name: 'Money' })).toHaveAttribute('aria-current', 'page');
    expect(screen.queryByRole('link', { name: 'Packages' })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Operations' })).not.toBeInTheDocument();
  });

  it('lets a Founder confirmation return to the tab that asked for it', () => {
    const origin = 'https://app.example';
    for (const path of ['/admin/sales-and-money', '/admin/sales-and-money/money'])
      expect(normalizeOidcCallback(path, 'LOGIN', origin)).toEqual({ intent: 'LOGIN', callbackPath: path });
    expect(normalizeOidcCallback('/admin/sales-and-money/other', 'LOGIN', origin)).toBeNull();
  });
});
