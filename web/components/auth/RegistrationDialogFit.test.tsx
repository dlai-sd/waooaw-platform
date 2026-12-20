// Implements: work-contracts/WC-221-ai-native-trial-recovery.md G-01 (dialog fits the screen), A-09 (inline checks, review list)
// Constitutional basis: C-059 (Implementation Traceability), C-071 (Accessible interaction)

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { RegistrationFlow } from './RegistrationFlow';
import { getIdentityMessages } from '@/lib/identity-messages';
import { checkOurWebsite } from '@/lib/registration-site';

const registrationId = '8f6f7550-98c7-4a8f-bd63-36f07ee15c9d';
const siteKey = 'waooaw:native:registration-website';
const draftKey = 'waooaw:identity:registration-draft';
const originalFetch = global.fetch;
jest.mock('next/navigation', () => ({ useRouter: () => ({ replace: jest.fn(), refresh: jest.fn() }) }));
jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));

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
const reviewStep = {
  ...profileStep,
  state: 'READY_TO_COMPLETE',
  nextAction: 'COMPLETE_REGISTRATION',
  mobileVerified: true,
  maskedMobile: '+91 ******8900',
};
const jsonResponse = (body: unknown) => Promise.resolve({ ok: true, status: 200, json: async () => body } as Response);
const css = readFileSync(join(__dirname, '../../app/registration-dialog.css'), 'utf8');
const rule = (selector: string) => {
  const start = css.indexOf(`\n${selector} {`);
  return start < 0 ? '' : css.slice(start, css.indexOf('}', start));
};

beforeEach(() => {
  sessionStorage.clear();
  Object.defineProperty(crypto, 'randomUUID', {
    configurable: true,
    value: jest.fn(() => '11111111-1111-4111-8111-111111111111'),
  });
});
afterEach(() => {
  global.fetch = originalFetch;
});

function fill(labels: Record<string, string>) {
  for (const [label, value] of Object.entries(labels))
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
}
const profileBodies = () =>
  jest
    .mocked(fetch)
    .mock.calls.map((call) => JSON.parse(String(call[1]?.body)))
    .filter((body) => body.action === 'profile');

describe('the registration dialog fits the screen (G-01)', () => {
  it('keeps every step action row in a pinned container', async () => {
    global.fetch = jest.fn(() => jsonResponse(profileStep));
    const { unmount } = render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);

    const save = await screen.findByRole('button', { name: /Save and continue/ });
    expect(save.closest('.registration-actions')).not.toBeNull();
    expect(save.closest('.registration-scroll')).not.toBeNull();
    unmount();

    global.fetch = jest.fn(() => jsonResponse(reviewStep));
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);
    const register = await screen.findByRole('button', { name: 'Register' });
    expect(register.closest('.registration-actions')).not.toBeNull();
  });

  it('is pinned, scrolls its fields and fits the visible height in the stylesheet', () => {
    expect(rule('.registration-view .registration-actions')).toMatch(/position:\s*sticky/);
    expect(rule('.registration-view .registration-actions')).toMatch(/inset-block-end:\s*0/);
    expect(rule('.registration-view .registration-scroll')).toMatch(/overflow-y:\s*auto/);
    expect(rule('.auth-dialog .auth-view.registration-view')).toMatch(/max-height:\s*calc\(100dvh/);
    expect(rule('.auth-dialog .auth-view.registration-view')).toMatch(/overflow:\s*hidden/);
    expect(css).toMatch(/@media \(max-height:\s*820px\)/);
    expect(
      rule(
        '.registration-view .registration-actions .primary-command,\n.registration-view .registration-actions .text-command,\n.registration-view .registration-review-edit'
      )
    ).toMatch(/min-height:\s*44px/);
  });

  it('writes no raw colour: every colour comes from a token', () => {
    expect(css).not.toMatch(/#[0-9a-f]{3,8}\b|rgba?\(|hsla?\(/i);
  });
});

describe('inline checks on the profile step (A-09)', () => {
  beforeEach(() => {
    global.fetch = jest.fn(() => jsonResponse(profileStep));
  });

  it('shows a message under each missing required field and focuses the first one', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);
    fireEvent.change(await screen.findByLabelText('Your name'), { target: { value: 'Asha' } });

    const form = screen.getByLabelText('Your name').closest('form');
    if (!form) throw new Error('Profile form is required');
    expect(form).toHaveAttribute('novalidate');
    fireEvent.submit(form);

    const business = screen.getByLabelText('Business name');
    expect(business).toHaveAttribute('aria-invalid', 'true');
    expect(business).toHaveFocus();
    expect(business).toHaveAccessibleDescription(/Enter your business name\./);
    expect(screen.getByLabelText('Type of business')).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getAllByRole('alert').map((node) => node.textContent)).toEqual(
      expect.arrayContaining(['Enter your business name.', 'Enter your type of business.'])
    );
    expect(screen.getByLabelText('Your name')).not.toHaveAttribute('aria-invalid');
    expect(profileBodies()).toHaveLength(0);
  });

  it.each(['hi', 'mr'] as const)('says the missing name and the bad website in %s', async (language) => {
    const messages = getIdentityMessages(language);
    render(<RegistrationFlow locale={language} messages={messages} />);
    const name = await screen.findByLabelText(messages.displayName);
    const form = name.closest('form');
    if (!form) throw new Error('Profile form is required');
    fireEvent.submit(form);
    expect(screen.getByText(messages.nameRequired)).toHaveAttribute('role', 'alert');
    expect(messages.nameRequired).not.toEqual(getIdentityMessages('en').nameRequired);

    fireEvent.change(screen.getByLabelText(/^(हमारी|आमची) वेबसाइट/), { target: { value: 'not a url' } });
    fireEvent.submit(form);
    expect(screen.getByText(messages.websiteInvalid)).toHaveAttribute('role', 'alert');
    expect(messages.websiteInvalid).not.toEqual(getIdentityMessages('en').websiteInvalid);
  });

  it('refuses a website that is not an address, then accepts a bare domain as https', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);
    await screen.findByLabelText('Your name');
    fill({ 'Your name': 'Asha', 'Business name': 'Field Works', 'Type of business': 'Farm supplies' });
    const website = screen.getByLabelText(/Our website/);
    fireEvent.change(website, { target: { value: 'not a url' } });

    const form = website.closest('form');
    if (!form) throw new Error('Profile form is required');
    fireEvent.submit(form);

    expect(website).toHaveAttribute('aria-invalid', 'true');
    expect(website).toHaveFocus();
    expect(website).toHaveAccessibleDescription(/Enter a web address such as example\.com/);
    expect(screen.getByRole('alert')).toHaveTextContent(getIdentityMessages('en').websiteInvalid);
    expect(profileBodies()).toHaveLength(0);

    fireEvent.change(website, { target: { value: 'example.com' } });
    expect(website).not.toHaveAttribute('aria-invalid');
    fireEvent.submit(form);

    await waitFor(() => expect(profileBodies()).toHaveLength(1));
    expect(JSON.stringify(profileBodies()[0])).not.toContain('example.com');
    expect(sessionStorage.getItem(siteKey)).toBe('https://example.com');
  });

  it('allows the website to stay empty', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);
    await screen.findByLabelText('Your name');
    fill({ 'Your name': 'Asha', 'Business name': 'Field Works', 'Type of business': 'Farm supplies' });
    const form = screen.getByLabelText('Your name').closest('form');
    if (!form) throw new Error('Profile form is required');
    fireEvent.submit(form);

    await waitFor(() => expect(profileBodies()).toHaveLength(1));
  });
});

describe('checkOurWebsite', () => {
  it.each([
    ['', true, ''],
    ['example.com', true, 'https://example.com'],
    ['  example.org/menu ', true, 'https://example.org/menu'],
    ['http://example.com', true, 'http://example.com'],
    ['https://www.example.com/a?b=1', true, 'https://www.example.com/a?b=1'],
    ['not a url', false, 'not a url'],
    ['notaurl', false, 'notaurl'],
    ['ftp://example.com', false, 'ftp://example.com'],
    ['javascript:alert(1)', false, 'javascript:alert(1)'],
    ['https://user:pw@example.com', false, 'https://user:pw@example.com'],
    ['exa mple.com', false, 'exa mple.com'],
  ])('reads %j as valid=%s', (typed, valid, value) => {
    expect(checkOurWebsite(typed)).toEqual({ valid, value });
  });
});

describe('the review step lists what was entered (A-09)', () => {
  beforeEach(() => {
    sessionStorage.setItem(
      draftKey,
      JSON.stringify({ displayName: 'Asha Rao', businessName: 'Field Works', businessDomain: 'Farm supplies' })
    );
    sessionStorage.setItem(siteKey, 'example.com');
    global.fetch = jest.fn(() => jsonResponse(reviewStep));
  });

  it('shows name, business, kind, website and the masked WhatsApp number, with Edit and Register', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);

    const list = await screen.findByRole('heading', { name: 'Check your details' });
    const details = within(list.closest('section') as HTMLElement);
    expect(details.getByText('Asha Rao')).toBeVisible();
    expect(details.getByText('Field Works')).toBeVisible();
    expect(details.getByText('Farm supplies')).toBeVisible();
    expect(details.getByText('https://example.com')).toBeVisible();
    expect(details.getByText('+91 ******8900')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Edit' })).toBeEnabled();
    expect(screen.getByRole('button', { name: 'Register' })).toBeEnabled();
  });

  it('leaves out the website when none was given', async () => {
    sessionStorage.removeItem(siteKey);
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);

    const list = await screen.findByRole('heading', { name: 'Check your details' });
    expect(within(list.closest('section') as HTMLElement).queryByText('Our website')).not.toBeInTheDocument();
  });

  it('goes back to the profile step with the values, and saving returns to the review', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Edit' }));

    const name = screen.getByLabelText('Your name');
    expect(name).toHaveValue('Asha Rao');
    fireEvent.change(name, { target: { value: 'Asha R' } });
    fireEvent.click(screen.getByRole('button', { name: /Save and continue/ }));

    await waitFor(() => expect(profileBodies()).toHaveLength(1));
    expect(profileBodies()[0]).toMatchObject({ displayName: 'Asha R', businessName: 'Field Works' });
    expect(await screen.findByRole('heading', { name: 'Check your details' })).toBeVisible();
  });

  it('lets Cancel in the edit return to the review without sending anything', async () => {
    render(<RegistrationFlow locale="en" messages={getIdentityMessages('en')} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Edit' }));
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));

    expect(await screen.findByRole('heading', { name: 'Check your details' })).toBeVisible();
    expect(profileBodies()).toHaveLength(0);
  });
});
