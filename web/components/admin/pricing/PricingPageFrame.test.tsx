// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-05
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-03, F-07
// Constitutional basis: C-023, C-059, C-063, C-088

import { render, screen } from '@testing-library/react';
import { PricingPageFrame } from './PricingPageFrame';

test('the frame titles the page, marks the current section and renders its content', () => {
  render(
    <PricingPageFrame current="/admin/pricing/rates" intro="Thread rates." title="Rates">
      <p>content</p>
    </PricingPageFrame>
  );

  expect(screen.getByRole('heading', { level: 1, name: 'Rates' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Rates' })).toHaveAttribute('aria-current', 'page');
  expect(screen.getByRole('link', { name: 'Packages' })).not.toHaveAttribute('aria-current');
  expect(screen.getByRole('navigation', { name: 'Pricing sections' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Rates' })).toHaveClass('primary-command');
  expect(screen.getByRole('link', { name: 'Packages' })).toHaveClass('secondary-link');
  expect(screen.getByText('content')).toBeInTheDocument();
});

test('Packages and Offerability are tabs of Pricing, so no other page lists them', () => {
  render(
    <PricingPageFrame current="/admin/pricing/offerability" intro="Offer check." title="Offerability">
      <p>content</p>
    </PricingPageFrame>
  );

  expect(screen.getAllByRole('link')).toHaveLength(9);
  expect(screen.getByRole('link', { name: 'Packages' })).toHaveAttribute('href', '/admin/pricing/packages');
  expect(screen.getByRole('link', { name: 'Offerability' })).toHaveAttribute('aria-current', 'page');
  expect(screen.getByRole('link', { name: 'Offerability' })).toHaveAttribute('href', '/admin/pricing/offerability');
});
