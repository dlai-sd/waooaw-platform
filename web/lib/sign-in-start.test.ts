/** @jest-environment node */

import { startSignIn } from '@/lib/sign-in-start';
import { getCsrfToken } from 'next-auth/react';

jest.mock('next-auth/react', () => ({ getCsrfToken: jest.fn() }));

const options = { callbackUrl: '/home', waooawIntent: 'LOGIN' };
const refused = () => new Response(JSON.stringify({ code: 'IDENTITY_DEPENDENCY_UNAVAILABLE' }), { status: 503 });
const started = () => new Response(JSON.stringify({ url: 'https://identity.example/auth' }));

describe('startSignIn', () => {
  const fetchMock = jest.fn();
  const navigate = jest.fn();

  beforeEach(() => {
    jest.resetAllMocks();
    jest.mocked(getCsrfToken).mockResolvedValue('csrf-value');
    Object.defineProperty(globalThis, 'fetch', { configurable: true, value: fetchMock });
  });

  it('posts the start with the csrf token and follows the returned url', async () => {
    fetchMock.mockResolvedValueOnce(started());

    await startSignIn('keycloak', options, { prompt: 'login' }, navigate);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/auth/signin/keycloak?prompt=login');
    expect(String(init.body)).toContain('csrfToken=csrf-value');
    expect(navigate).toHaveBeenCalledWith('https://identity.example/auth');
  });

  it('retries once on 503 IDENTITY_DEPENDENCY_UNAVAILABLE with a fresh csrf token', async () => {
    jest.mocked(getCsrfToken).mockResolvedValueOnce('first-csrf').mockResolvedValueOnce('second-csrf');
    fetchMock.mockResolvedValueOnce(refused()).mockResolvedValueOnce(started());

    await startSignIn('keycloak', options, undefined, navigate);

    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(String(fetchMock.mock.calls[0][1].body)).toContain('csrfToken=first-csrf');
    expect(String(fetchMock.mock.calls[1][1].body)).toContain('csrfToken=second-csrf');
    expect(navigate).toHaveBeenCalledWith('https://identity.example/auth');
  });

  it('fails after the one retry so the caller can show its error', async () => {
    fetchMock.mockResolvedValue(refused());

    await expect(startSignIn('keycloak', options, undefined, navigate)).rejects.toThrow('Sign-in could not start');

    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(navigate).not.toHaveBeenCalled();
  });

  it('does not retry any other refusal', async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ code: 'IDENTITY_ACTION_DENIED' }), { status: 400 }));

    await expect(startSignIn('keycloak', options, undefined, navigate)).rejects.toThrow('Sign-in could not start');

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});
