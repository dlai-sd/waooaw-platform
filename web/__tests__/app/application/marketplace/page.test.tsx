import { fireEvent, render, screen } from '@testing-library/react';
import MarketplacePage from '@/app/(application)/marketplace/page';
import { resolveHireQuote } from '@/lib/api/hire-quote';
import { getIdentitySession } from '@/lib/api/identity';
import { browseMarketplaceProfessionals } from '@/lib/api/professionals';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import { getRequestI18n } from '@/lib/i18n-server';
import { getServerAccessToken } from '@/lib/server-auth';

jest.mock('@/lib/api/professionals', () => ({ browseMarketplaceProfessionals: jest.fn() }));
jest.mock('@/lib/api/relationships', () => ({ listEmploymentRelationships: jest.fn() }));
jest.mock('@/lib/api/hire-quote', () => ({ resolveHireQuote: jest.fn() }));
jest.mock('@/lib/api/identity', () => ({ getIdentitySession: jest.fn() }));
jest.mock('@/lib/i18n-server', () => ({ getRequestI18n: jest.fn() }));
jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: jest.fn() }));

const quote = {
  packageCode: 'STARTER',
  currency: 'INR',
  grossAmountInrPaise: 354000,
  gstAmountInrPaise: 54000,
  basePriceInrPaise: 300000,
  cadence: 'MONTHLY',
  billingPeriodDays: 30,
  quoteVersion: 'e'.repeat(64),
};
const listing = {
  schemaVersion: '1.0.0',
  producedAt: new Date('2026-09-15T00:00:00Z'),
  items: [
    {
      professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
      version: '1.0.0',
      displayName: 'Digital Marketing Agent',
      disclosurePath: '/marketplace/digital-marketing',
      availableIntents: new Set(['TRIAL', 'HIRE']),
      disclosureRevision: '1.0.0',
      termsVersion: '2026-07-18',
      suitability: ['Build an evidence-backed marketing plan.'],
      capabilitySignals: ['Customer Profiling', 'Market Research', 'Content Strategy'],
      limitations: ['No guaranteed outcome'],
      customerRights: ['Stop at any time'],
      eligibility: { eligible: true, explanation: 'Available for your business.' },
      trial: { available: true, durationDays: 14, paidApiCallsAllowed: false, externalActionsAllowed: false },
      evidencePosture: 'Every claim links to retained evidence.',
      offerabilityState: 'OFFERABLE',
      trialTerms: '14-day governed trial',
      nextAction: 'VIEW_DISCLOSURE',
    },
  ],
};

beforeEach(() => {
  jest.clearAllMocks();
  jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready' } as never);
  jest.mocked(listEmploymentRelationships).mockResolvedValue({ items: [] } as never);
  jest.mocked(getRequestI18n).mockResolvedValue({
    locale: 'en',
    messages: { returnHome: 'Return home' },
  } as never);
});

it('does not browse Marketplace without an authenticated access token', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue(undefined);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(screen.getByRole('heading', { name: 'Marketplace unavailable' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login');
  expect(browseMarketplaceProfessionals).not.toHaveBeenCalled();
});

it('uses the authenticated visitor token only for the published Marketplace projection', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue({
    schemaVersion: '1.0.0',
    producedAt: new Date('2026-09-15T00:00:00Z'),
    items: [],
  });

  render(await MarketplacePage({ searchParams: Promise.resolve({ q: 'marketing' }) }));

  expect(browseMarketplaceProfessionals).toHaveBeenCalledWith('visitor-access-token', { q: 'marketing' });
  expect(screen.getByRole('heading', { name: 'No professionals found' })).toBeInTheDocument();
});

it('uses the canonical disclosure route and preserves each available intent', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(listing as never);
  jest.mocked(resolveHireQuote).mockResolvedValue({ kind: 'quote', quote });

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(resolveHireQuote).toHaveBeenCalledWith('visitor-access-token', 'DIGITAL_MARKETING_LOCAL_SERVICE', '1.0.0');
  expect(screen.queryByRole('button', { name: 'Start 14-day trial' })).not.toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Hire for ₹2,499.00' })).not.toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Review free 14-day Trial' })).toBeEnabled();
  expect(screen.getByRole('button', { name: 'Review Hire' })).toBeEnabled();
  expect(screen.getByRole('link', { name: 'Open expanded disclosure' })).toHaveAttribute(
    'href',
    '/marketplace/digital-marketing?professionalType=DIGITAL_MARKETING_LOCAL_SERVICE&version=1.0.0&intent=trial'
  );
  expect(document.querySelector('a[href*="digital-marketing-local-service"]')).not.toBeInTheDocument();
  expect(screen.queryByText('DIGITAL_MARKETING_LOCAL_SERVICE')).not.toBeInTheDocument();
  expect(screen.queryByText(/Eligibility depends only/)).not.toBeInTheDocument();
  expect(screen.getByText('Build an evidence-backed marketing plan.')).toBeInTheDocument();
  expect(screen.getByRole('list', { name: 'Included capabilities' }).children).toHaveLength(3);
  expect(screen.getByText('No guaranteed outcome')).toBeInTheDocument();
  expect(screen.getByText('Stop at any time')).toBeInTheDocument();
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  expect(screen.queryByRole('link', { name: 'Terms' })).not.toBeInTheDocument();
  expect(screen.queryByRole('link', { name: 'Privacy Policy' })).not.toBeInTheDocument();
  expect(screen.getByText('14-day governed trial')).toBeInTheDocument();
  expect(screen.queryByRole('search')).not.toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Apply' })).not.toBeInTheDocument();

  fireEvent.click(screen.getByRole('button', { name: 'Review Hire' }));

  expect(screen.getByRole('heading', { name: 'Hire checkout' })).toBeInTheDocument();
  expect(screen.getByRole('checkbox')).not.toBeChecked();
});

it('shows a professional without an experience declaration as not open yet, with no Trial or Hire choice', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue({
    ...listing,
    items: [
      {
        ...listing.items[0],
        availableIntents: new Set(),
        eligibility: { eligible: false, explanation: 'This professional is not open yet.' },
        offerabilityState: 'NOT_OFFERABLE',
        nextAction: 'NONE',
      },
    ],
  } as never);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(resolveHireQuote).not.toHaveBeenCalled();
  expect(screen.getByRole('heading', { name: 'This professional is not open yet.' })).toBeInTheDocument();
  expect(screen.getByText('Not open yet')).toBeInTheDocument();
  expect(screen.queryByText('Available now')).not.toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Review free 14-day Trial' })).not.toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Review Hire' })).not.toBeInTheDocument();
});

it('shows the amount from the for-sale package quote and never the descriptor price in the listing', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  const staleDescriptor = {
    indicativePrice: { currency: 'INR', amountInrPaise: 249900, cadence: 'MONTHLY', qualification: 'Indicative' },
  };
  jest
    .mocked(browseMarketplaceProfessionals)
    .mockResolvedValue({ ...listing, items: [{ ...listing.items[0], ...staleDescriptor }] } as never);
  jest.mocked(resolveHireQuote).mockResolvedValue({ kind: 'quote', quote });

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(screen.getByText('₹3,540.00')).toBeInTheDocument();
  expect(screen.queryByText('₹2,499.00')).not.toBeInTheDocument();
});

it.each([
  ['no package is for sale', { kind: 'not-offered' }, 'Hire opens once the monthly price is set up'],
  ['the billing owner is unavailable', { kind: 'unavailable' }, 'Price cannot be shown right now'],
])('shows no amount and no way to hire when %s', async (_name, outcome, reason) => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(listing as never);
  jest.mocked(resolveHireQuote).mockResolvedValue(outcome as never);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(screen.getByText(reason)).toBeInTheDocument();
  expect(screen.queryByText(/₹/)).not.toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Review Hire' })).toBeDisabled();
  expect(screen.getByRole('button', { name: 'Review free 14-day Trial' })).toBeEnabled();
});

const relationship = {
  professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
  acquisitionMode: 'TRIAL',
  lifecycleState: 'TRIAL_ACTIVE',
  trialStatus: 'ACTIVE',
};

it('tells a customer who already has a Trial for this professional, instead of offering another', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(listing as never);
  jest.mocked(resolveHireQuote).mockResolvedValue({ kind: 'quote', quote });
  jest.mocked(listEmploymentRelationships).mockResolvedValue({ items: [relationship] } as never);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(listEmploymentRelationships).toHaveBeenCalledWith('visitor-access-token');
  expect(screen.getByText('You already have a Trial')).toBeVisible();
  expect(screen.getByRole('link', { name: 'Open My Agents' })).toHaveAttribute('href', '/professionals/mine');
  expect(screen.queryByRole('button', { name: 'Review free 14-day Trial' })).not.toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Review Hire' })).toBeEnabled();
});

it.each([
  ['has no relationships yet', []],
  ['has a Trial that has ended', [{ ...relationship, trialStatus: 'EXPIRED' }]],
  ['has a Trial for another professional', [{ ...relationship, professionalType: 'OTHER_PROFESSIONAL' }]],
  ['has hired this professional', [{ ...relationship, acquisitionMode: 'HIRE', lifecycleState: 'ACTIVE' }]],
])('still offers the Trial to a customer who %s', async (_name, items) => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(listing as never);
  jest.mocked(resolveHireQuote).mockResolvedValue({ kind: 'quote', quote });
  jest.mocked(listEmploymentRelationships).mockResolvedValue({ items } as never);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(screen.getByRole('button', { name: 'Review free 14-day Trial' })).toBeEnabled();
  expect(screen.queryByText('You already have a Trial')).not.toBeInTheDocument();
});

it('still offers the Trial when the Trial list cannot be read', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(listing as never);
  jest.mocked(resolveHireQuote).mockResolvedValue({ kind: 'quote', quote });
  jest.mocked(listEmploymentRelationships).mockRejectedValue(new Error('upstream unavailable'));
  jest.spyOn(console, 'error').mockImplementation(() => undefined);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(screen.getByRole('button', { name: 'Review free 14-day Trial' })).toBeEnabled();
});

it('does not read relationships for an unregistered customer', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'registration-required' } as never);
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(listing as never);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(listEmploymentRelationships).not.toHaveBeenCalled();
});

it('asks an unregistered customer to register and never looks up a price they cannot be quoted', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
  jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'registration-required' } as never);
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(listing as never);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(resolveHireQuote).not.toHaveBeenCalled();
  expect(screen.getByText('Complete registration to see the price')).toBeInTheDocument();
  expect(screen.queryByText('Price cannot be shown right now')).not.toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Complete registration' })).toHaveAttribute(
    'href',
    '/register?returnTo=%2Fmarketplace'
  );
});
