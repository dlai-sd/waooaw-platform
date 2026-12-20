// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008)
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003
// Constitutional basis: C-001, C-059, C-101
// Constitutional basis: C-059, C-063, C-101

import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { TrialStart } from '@/components/acquisition/TrialStart';
import { RegistrationFlow } from '@/components/auth/RegistrationFlow';
import { getIdentityMessages } from '@/lib/identity-messages';
import { PUBLIC_NOTICE_VERSION, noticeDigest } from '@/lib/public-notice';
import { registrationWhyCatalogues } from '@/lib/registration-why-copy';

const registrationId = '8f6f7550-98c7-4a8f-bd63-36f07ee15c9d';
const siteKey = 'waooaw:native:registration-website';
const originalFetch = global.fetch;
jest.mock('next/navigation', () => ({ useRouter: () => ({ replace: jest.fn(), refresh: jest.fn() }) }));
jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));
jest.mock('@/components/acquisition/AcquisitionContinuation', () => ({
  AcquisitionContinuation: (props: object) => <output data-testid="continuation">{JSON.stringify(props)}</output>,
}));

const start = {
  professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
  professionalVersion: '1.0.0',
  intent: 'trial' as const,
  disclosureRevision: '1.0.0',
  termsVersion: '2026-07-18',
  idempotencyKey: '11111111-1111-4111-8111-111111111111',
  contractAcceptance: 'ACCEPT_EMPLOYMENT_CONTRACT' as const,
};

const profileStep = {
  registrationId,
  state: 'PROFILE_COMPLETION_REQUIRED',
  nextAction: 'COMPLETE_PROFILE',
  authenticationPath: 'GOOGLE',
  providerLabel: 'google',
  emailVerified: true,
  mobileVerified: false,
  maskedEmail: 'a***@example.com',
  profile: {},
  expiresAt: new Date(),
  updatedAt: new Date(),
};
const jsonResponse = (body: unknown) => Promise.resolve({ ok: true, status: 200, json: async () => body } as Response);

describe('our website at sign-up (R067)', () => {
  beforeEach(() => {
    sessionStorage.clear();
    Object.defineProperty(crypto, 'randomUUID', {
      configurable: true,
      value: jest.fn(() => '11111111-1111-4111-8111-111111111111'),
    });
    global.fetch = jest.fn(() => jsonResponse(profileStep));
  });
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('asks for it as an optional field with the reason beside it, and does not require it', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);

    const field = await screen.findByLabelText(/Our website/);
    expect(field).not.toBeRequired();
    expect(screen.getByLabelText(/Our website/).closest('label')).toHaveTextContent('(optional)');
    expect(field).toHaveAccessibleDescription(/So I can read our site and tell us what I find\./);
    expect(screen.getByLabelText('Business name')).toBeRequired();
  });

  it('keeps it in the browser session only: the registration is never sent it', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);

    fireEvent.change(await screen.findByLabelText('Your name'), { target: { value: 'Asha' } });
    fireEvent.change(screen.getByLabelText('Business name'), { target: { value: 'Field Works' } });
    fireEvent.change(screen.getByLabelText('Type of business'), { target: { value: 'Farm supplies' } });
    fireEvent.change(screen.getByLabelText(/Our website/), { target: { value: '  example.org/menu ' } });
    expect(sessionStorage.getItem(siteKey)).toBe('example.org/menu');

    const form = screen.getByLabelText('Your name').closest('form');
    if (!form) throw new Error('Profile form is required');
    fireEvent.submit(form);
    await waitFor(() => expect(jest.mocked(fetch)).toHaveBeenCalledTimes(2));
    const body = String(jest.mocked(fetch).mock.calls[1][1]?.body);
    expect(JSON.parse(body)).toMatchObject({ action: 'profile', businessName: 'Field Works' });
    expect(body).not.toContain('example.org');
    expect(body.toLowerCase()).not.toContain('website');
    expect(String(sessionStorage.getItem('waooaw:identity:registration-draft'))).not.toContain('example.org');
  });

  it('is empty when none was given, and clearing it forgets it', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);

    const field = await screen.findByLabelText(/Our website/);
    expect(field).toHaveValue('');
    fireEvent.change(field, { target: { value: 'example.org' } });
    fireEvent.change(field, { target: { value: '' } });
    expect(sessionStorage.getItem(siteKey)).toBeNull();
  });

  it.each(['hi', 'mr'] as const)('says why in %s, in the shared-team voice', async (language) => {
    render(<RegistrationFlow locale={language} messages={getIdentityMessages(language)} />);

    const field = await screen.findByLabelText(/^(हमारी|आमची) वेबसाइट/);
    expect(field).toHaveAccessibleDescription(registrationWhyCatalogues[language]?.website as string);
    expect(registrationWhyCatalogues[language]?.website).not.toEqual(registrationWhyCatalogues.en?.website);
  });
});

describe('the trial start carries the website given at sign-up with the consent record (WC222-R003)', () => {
  beforeEach(() => sessionStorage.clear());

  it('sends the record with the website normalised, and forgets the kept copy', () => {
    sessionStorage.setItem(siteKey, 'example.org/menu');
    render(<TrialStart {...start} locale="en" />);

    expect(JSON.parse(screen.getByTestId('continuation').textContent ?? '{}')).toEqual({
      ...start,
      publicNotice: {
        noticeVersion: PUBLIC_NOTICE_VERSION,
        textDigest: noticeDigest('en'),
        language: 'en',
        scope: ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'],
        websiteUrl: 'https://example.org/menu',
      },
    });
    expect(sessionStorage.getItem(siteKey)).toBeNull();
  });

  it('sends the record without a website when none was given, in the page language when none is passed', () => {
    document.documentElement.lang = 'mr';
    render(<TrialStart {...start} />);

    const sent = JSON.parse(screen.getByTestId('continuation').textContent ?? '{}');
    expect(sent.publicNotice).toEqual({
      noticeVersion: PUBLIC_NOTICE_VERSION,
      textDigest: noticeDigest('mr'),
      language: 'mr',
      scope: ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'],
    });
    expect(Object.keys(sent)).not.toContain('locale');
    document.documentElement.lang = '';
  });
});
