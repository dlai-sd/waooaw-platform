import { fireEvent, render, screen } from '@testing-library/react';
import MarketplacePage from '@/app/(application)/marketplace/page';
import { resolveHireQuote } from '@/lib/api/hire-quote';
import { getCustomerProfile, getIdentitySession } from '@/lib/api/identity';
import { listAgentPackages } from '@/lib/api/native-packages';
import { nativeUiOn } from '@/lib/api/native-outputs';
import { browseMarketplaceProfessionals } from '@/lib/api/professionals';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import { getRequestI18n } from '@/lib/i18n-server';
import { getServerAccessToken } from '@/lib/server-auth';
import { resolvePlatformAccess } from '@/lib/platform-access-server';

jest.mock('@/lib/api/professionals', () => ({ browseMarketplaceProfessionals: jest.fn() }));
jest.mock('@/lib/api/relationships', () => ({ listEmploymentRelationships: jest.fn() }));
jest.mock('@/lib/api/hire-quote', () => ({ resolveHireQuote: jest.fn() }));
jest.mock('@/lib/api/identity', () => ({ getIdentitySession: jest.fn(), getCustomerProfile: jest.fn() }));
jest.mock('@/lib/api/native-packages', () => ({ listAgentPackages: jest.fn() }));
jest.mock('@/lib/api/native-outputs', () => ({ nativeUiOn: jest.fn() }));
jest.mock('@/lib/i18n-server', () => ({ getRequestI18n: jest.fn() }));
jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: jest.fn() }));
jest.mock('@/lib/platform-access-server', () => ({ resolvePlatformAccess: jest.fn() }));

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
  jest.mocked(resolvePlatformAccess).mockResolvedValue({ administrator: false, founder: false } as never);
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

it('tells a Founder or staff account that customer pages are for customers, and offers no registration (WC-221 F-12)', async () => {
  jest.mocked(getServerAccessToken).mockResolvedValue('founder-access-token');
  jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'registration-required' } as never);
  jest.mocked(resolvePlatformAccess).mockResolvedValue({ administrator: true, founder: true } as never);
  jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(listing as never);

  render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

  expect(screen.getByText(/This is a Founder account\. Customer pages are for customers\./)).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Open Founder home' })).toHaveAttribute('href', '/founder');
  expect(screen.queryByRole('link', { name: 'Complete registration' })).not.toBeInTheDocument();
  expect(screen.queryByText(/Create your account/)).not.toBeInTheDocument();
});

describe('the Founder switch carried by the Marketplace answer (journey step J0)', () => {
  const withSwitch = (nativeTrialCard?: boolean) =>
    ({ ...listing, ...(nativeTrialCard === undefined ? {} : { nativeTrialCard }) }) as never;

  beforeEach(() => {
    jest.mocked(getServerAccessToken).mockResolvedValue('visitor-access-token');
    jest.mocked(resolveHireQuote).mockResolvedValue({ kind: 'quote', quote });
    jest.mocked(getCustomerProfile).mockResolvedValue({ organizationDisplayName: 'Acme' } as never);
    jest.mocked(listAgentPackages).mockResolvedValue([]);
  });

  it('shows the frozen card to a customer with no trial relationship when the switch is on', async () => {
    jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(withSwitch(true));

    const { container } = render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

    expect(container.querySelector('.nt-offer-item')).toBeInTheDocument();
    expect(listAgentPackages).toHaveBeenCalledWith('visitor-access-token', 'DIGITAL_MARKETING_LOCAL_SERVICE', '1.0.0');
    expect(nativeUiOn).not.toHaveBeenCalled();
  });

  it('keeps the delivered card when the answer says the switch is off', async () => {
    jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(withSwitch(false));

    const { container } = render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

    expect(container.querySelector('.nt-offer-item')).not.toBeInTheDocument();
    expect(listAgentPackages).not.toHaveBeenCalled();
    expect(nativeUiOn).not.toHaveBeenCalled();
  });

  it('falls back to the relationship probe when an older answer carries no flag', async () => {
    jest.mocked(browseMarketplaceProfessionals).mockResolvedValue(withSwitch());
    jest.mocked(listEmploymentRelationships).mockResolvedValue({ items: [{ relationshipId: 'rel-1' }] } as never);
    jest.mocked(nativeUiOn).mockResolvedValue(true);

    const { container } = render(await MarketplacePage({ searchParams: Promise.resolve({}) }));

    expect(nativeUiOn).toHaveBeenCalledWith('visitor-access-token', 'rel-1');
    expect(container.querySelector('.nt-offer-item')).toBeInTheDocument();
  });
});
