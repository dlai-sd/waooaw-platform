import type { IdentityProvider } from '@/lib/api/generated/models/IdentityProvider';
import { getIdentitySession, listIdentityProviders } from '@/lib/api/identity';
import { getRequestI18n } from '@/lib/i18n-server';
import { noPlatformAccess } from '@/lib/platform-access';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { getServerAccessToken } from '@/lib/server-auth';
import { render, screen } from '@testing-library/react';
import { redirect } from 'next/navigation';
import { LoginView } from './LoginView';
import { RegisterView } from './RegisterView';

jest.mock('next/navigation', () => ({ redirect: jest.fn() }));
jest.mock('@/lib/api/identity', () => ({ getIdentitySession: jest.fn(), listIdentityProviders: jest.fn() }));
jest.mock('@/lib/i18n-server', () => ({ getRequestI18n: jest.fn() }));
jest.mock('@/lib/platform-access-server', () => ({ resolvePlatformAccess: jest.fn() }));
jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: jest.fn() }));
jest.mock('./ProviderCommands', () => ({
  ProviderCommands: ({
    callbackUrl,
    intent,
    providers,
    resetSessionBeforeLaunch,
    resumeProvider,
  }: {
    callbackUrl: string;
    intent: string;
    providers: IdentityProvider[];
    resetSessionBeforeLaunch?: boolean;
    resumeProvider?: IdentityProvider['id'];
  }) => (
    <div
      data-testid="provider-commands"
      data-callback-url={callbackUrl}
      data-intent={intent}
      data-reset-session={String(resetSessionBeforeLaunch === true)}
      data-resume-provider={resumeProvider}
    >
      {providers.length} providers
    </div>
  ),
}));
jest.mock('./RegistrationFlow', () => ({
  RegistrationFlow: ({ locale, returnTo }: { locale: string; returnTo: string }) => (
    <div data-testid="registration-flow" data-return-to={returnTo}>
      {locale}
    </div>
  ),
}));

const providers: IdentityProvider[] = [
  { id: 'GOOGLE', displayName: 'Google', authenticationPath: 'GOOGLE', availability: 'AVAILABLE' },
];

beforeEach(() => {
  jest.clearAllMocks();
  jest.mocked(getRequestI18n).mockResolvedValue({
    locale: 'en',
    messages: {
      login: 'Log in',
      secureAccess: 'Secure access',
      welcomeBack: 'Welcome back',
      identityBrokerDescription: 'Brokered identity',
      newToWaaoaw: 'New to WAOOAW?',
      createAccount: 'Create account',
    },
  } as Awaited<ReturnType<typeof getRequestI18n>>);
  jest.mocked(listIdentityProviders).mockResolvedValue(providers);
  jest.mocked(getServerAccessToken).mockResolvedValue(undefined);
  jest.mocked(resolvePlatformAccess).mockResolvedValue(noPlatformAccess);
  jest.mocked(redirect).mockImplementation(() => {
    throw new Error('NEXT_REDIRECT');
  });
});

describe('authentication views', () => {
  it('renders login providers with a safe callback target', async () => {
    render(await LoginView({ searchParams: Promise.resolve({ returnTo: 'https://example.com' }) }));

    expect(screen.getByRole('img', { name: 'WAOOAW' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Log in to WAOOAW' })).toBeInTheDocument();
    expect(screen.getByText("Don't have an account?")).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Register' })).toHaveAttribute('href', '/register?returnTo=%2Fhome');
    expect(screen.getByText('Welcome back.')).toBeInTheDocument();
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-callback-url', '/login?returnTo=%2Fhome');
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-intent', 'login');
    expect(screen.queryByRole('link', { name: 'Create account' })).not.toBeInTheDocument();
  });

  it('offers the synthetic customer sign-in only in Demo', async () => {
    const original = process.env.WAOOAW_ENVIRONMENT;
    try {
      process.env.WAOOAW_ENVIRONMENT = 'uat';
      const { unmount } = render(await LoginView({ searchParams: Promise.resolve({}) }));
      expect(screen.queryByRole('button', { name: /Synthetic Customer Sign-in/ })).not.toBeInTheDocument();
      unmount();

      process.env.WAOOAW_ENVIRONMENT = 'demo';
      render(await LoginView({ searchParams: Promise.resolve({}) }));
      expect(screen.getByRole('button', { name: /Synthetic Customer Sign-in/ })).toBeInTheDocument();
      expect(screen.getByTestId('provider-commands')).toBeInTheDocument();
    } finally {
      if (original === undefined) Reflect.deleteProperty(process.env, 'WAOOAW_ENVIRONMENT');
      else process.env.WAOOAW_ENVIRONMENT = original;
    }
  });

  it('preserves a safe protected target through registration', async () => {
    render(await LoginView({ searchParams: Promise.resolve({ returnTo: '/settings' }) }));

    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-callback-url', '/login?returnTo=%2Fsettings');
    expect(screen.getByRole('link', { name: 'Register' })).toHaveAttribute('href', '/register?returnTo=%2Fsettings');
  });

  it('sends an authenticated visitor without an account to Marketplace without registration', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'registration-required' });

    await expect(LoginView({ searchParams: Promise.resolve({ returnTo: '/settings' }) })).rejects.toThrow(
      'NEXT_REDIRECT'
    );

    expect(redirect).toHaveBeenCalledWith('/marketplace');
    expect(listIdentityProviders).not.toHaveBeenCalled();
  });

  it('lands a Founder on Founder home after sign-in, with or without a customer account, but honours an asked-for page', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(resolvePlatformAccess).mockResolvedValue({ ...noPlatformAccess, founder: true, administrator: true });

    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'registration-required' });
    await expect(LoginView({ searchParams: Promise.resolve({}) })).rejects.toThrow('NEXT_REDIRECT');
    expect(redirect).toHaveBeenLastCalledWith('/founder');

    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });
    await expect(LoginView({ searchParams: Promise.resolve({}) })).rejects.toThrow('NEXT_REDIRECT');
    expect(redirect).toHaveBeenLastCalledWith('/founder');

    await expect(LoginView({ searchParams: Promise.resolve({ returnTo: '/settings' }) })).rejects.toThrow(
      'NEXT_REDIRECT'
    );
    expect(redirect).toHaveBeenLastCalledWith('/settings');
  });

  it('keeps a customer on the customer start page after sign-in', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });

    await expect(LoginView({ searchParams: Promise.resolve({}) })).rejects.toThrow('NEXT_REDIRECT');

    expect(redirect).toHaveBeenLastCalledWith('/home');
  });

  it('falls back to provider login when an authenticated broker session has no access token', async () => {
    render(await LoginView({ searchParams: Promise.resolve({ returnTo: '/settings' }) }));

    expect(getIdentitySession).not.toHaveBeenCalled();
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-callback-url', '/login?returnTo=%2Fsettings');
  });

  it('continues an existing account to the safe target after broker return', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });

    await expect(LoginView({ searchParams: Promise.resolve({ returnTo: '/settings' }) })).rejects.toThrow(
      'NEXT_REDIRECT'
    );

    expect(redirect).toHaveBeenCalledWith('/settings');
    expect(listIdentityProviders).not.toHaveBeenCalled();
  });

  it('keeps an authenticated identity denial in bounded login recovery', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({
      kind: 'forbidden',
      code: 'IDENTITY_ACTION_DENIED',
      correlationId: 'correlation-403',
    });

    render(await LoginView({ searchParams: Promise.resolve({ returnTo: '/settings' }) }));

    expect(redirect).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveAttribute('data-reason-code', 'IDENTITY_ACTION_DENIED');
    expect(screen.getByText('Reference: correlation-403')).toBeInTheDocument();
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-intent', 'login');
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-reset-session', 'true');
  });

  it('keeps step-up recovery in the login modal', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'step-up', correlationId: 'correlation-step-up' });

    render(await LoginView({ searchParams: Promise.resolve({ returnTo: '/settings' }) }));

    expect(redirect).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveAttribute('data-reason-code', 'IDENTITY_STEP_UP_REQUIRED');
    expect(screen.getByText('Reference: correlation-step-up')).toBeInTheDocument();
  });

  it('offers a fresh provider login when existing session validation is temporarily unavailable', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'unavailable' });

    render(await LoginView({ searchParams: Promise.resolve({ returnTo: '/settings' }) }));

    expect(redirect).not.toHaveBeenCalled();
    expect(screen.getByRole('heading', { name: 'Log in to WAOOAW' })).toBeInTheDocument();
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-callback-url', '/login?returnTo=%2Fsettings');
  });

  it('offers projected providers before registration authentication', async () => {
    render(await RegisterView());

    expect(screen.getByRole('img', { name: 'WAOOAW' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Create your WAOOAW account' })).toBeInTheDocument();
    expect(screen.getByText('Start your professional journey.')).toBeInTheDocument();
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-callback-url', '/register?returnTo=%2Fhome');
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-intent', 'register');
    expect(screen.getByRole('link', { name: 'Log in' })).toHaveAttribute('href', '/login?returnTo=%2Fhome');
    expect(screen.getByRole('link', { name: 'Terms of Service' })).toHaveAttribute('href', '/terms');
    expect(screen.getByRole('link', { name: 'Privacy Policy' })).toHaveAttribute('href', '/privacy');
    expect(listIdentityProviders).toHaveBeenCalledTimes(1);
  });

  it('resumes the selected provider only after a completed registration session reset', async () => {
    render(
      await RegisterView({
        searchParams: Promise.resolve({ provider: 'GOOGLE', returnTo: '/settings', sessionReset: '1' }),
      })
    );

    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-resume-provider', 'GOOGLE');
    expect(screen.getByTestId('provider-commands')).toHaveAttribute(
      'data-callback-url',
      '/register?returnTo=%2Fsettings'
    );
  });

  it('does not resume an untrusted registration provider parameter', async () => {
    render(
      await RegisterView({
        searchParams: Promise.resolve({ provider: 'EMAIL', sessionReset: '1' }),
      })
    );

    expect(screen.getByTestId('provider-commands')).not.toHaveAttribute('data-resume-provider');
  });

  it('reuses the registration flow for an authenticated session', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'registration-required' });

    render(await RegisterView({ searchParams: Promise.resolve({ returnTo: '/settings' }) }));

    expect(screen.getByTestId('registration-flow')).toHaveTextContent('en');
    expect(screen.getByTestId('registration-flow')).toHaveAttribute('data-return-to', '/settings');
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
    expect(screen.queryByTestId('provider-commands')).not.toBeInTheDocument();
    expect(listIdentityProviders).not.toHaveBeenCalled();
  });

  it('continues a completed account safely instead of restarting registration', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });

    await expect(RegisterView({ searchParams: Promise.resolve({ returnTo: '/settings' }) })).rejects.toThrow(
      'NEXT_REDIRECT'
    );

    expect(redirect).toHaveBeenCalledWith('/settings');
    expect(listIdentityProviders).not.toHaveBeenCalled();
  });

  it.each(['forbidden', 'step-up'] as const)('routes typed %s registration denial to Login recovery', async (kind) => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest
      .mocked(getIdentitySession)
      .mockResolvedValue(kind === 'forbidden' ? { kind, code: 'IDENTITY_ACTION_DENIED' } : { kind });

    await expect(RegisterView({ searchParams: Promise.resolve({ returnTo: '/settings' }) })).rejects.toThrow(
      'NEXT_REDIRECT'
    );

    expect(redirect).toHaveBeenCalledWith('/login?returnTo=%2Fsettings');
    expect(listIdentityProviders).not.toHaveBeenCalled();
  });

  it('offers explicit registration authentication when session validation is unavailable', async () => {
    jest.mocked(getServerAccessToken).mockResolvedValue('access-token');
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'unavailable', correlationId: 'correlation-503' });

    render(await RegisterView({ searchParams: Promise.resolve({ returnTo: '/settings' }) }));

    expect(redirect).not.toHaveBeenCalled();
    expect(screen.getByTestId('provider-commands')).toHaveAttribute('data-intent', 'register');
    expect(screen.getByTestId('provider-commands')).toHaveAttribute(
      'data-callback-url',
      '/register?returnTo=%2Fsettings'
    );
  });
});
