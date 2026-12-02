import { InteractionRequiredAuthError } from '@azure/msal-browser';
import { azureVaultTokenSource } from './azure-vault-token';

const initialize = jest.fn().mockResolvedValue(undefined);
const loginPopup = jest.fn();
const acquireTokenSilent = jest.fn();
const acquireTokenPopup = jest.fn();
const getAllAccounts = jest.fn();

jest.mock('@azure/msal-browser', () => ({
  InteractionRequiredAuthError: class InteractionRequiredAuthError extends Error {},
  PublicClientApplication: jest.fn().mockImplementation(() => ({
    acquireTokenPopup,
    acquireTokenSilent,
    getAllAccounts,
    initialize,
    loginPopup,
  })),
}));

const source = () =>
  azureVaultTokenSource({ adminEmail: 'yogesh.khandge@dlaisd.com', clientId: 'client', tenantId: 'tenant' });

beforeEach(() => {
  jest.clearAllMocks();
  getAllAccounts.mockReturnValue([]);
  loginPopup.mockResolvedValue({ account: { username: 'yogesh.khandge@dlaisd.com' } });
  acquireTokenSilent.mockResolvedValue({ accessToken: 'silent-token' });
  acquireTokenPopup.mockResolvedValue({ accessToken: 'popup-token' });
});

test('signs in once when no matching account is known, then reads the token silently', async () => {
  const token = source();

  expect(await token()).toBe('silent-token');
  expect(loginPopup).toHaveBeenCalledWith(expect.objectContaining({ loginHint: 'yogesh.khandge@dlaisd.com' }));
});

test('reuses a matching account without another sign-in', async () => {
  getAllAccounts.mockReturnValue([{ username: 'YOGESH.KHANDGE@DLAISD.COM' }]);

  expect(await source()()).toBe('silent-token');
  expect(loginPopup).not.toHaveBeenCalled();
});

test('falls back to the popup when Azure needs interaction, and passes any other failure on', async () => {
  getAllAccounts.mockReturnValue([{ username: 'yogesh.khandge@dlaisd.com' }]);
  acquireTokenSilent.mockRejectedValueOnce(new InteractionRequiredAuthError('interaction'));
  expect(await source()()).toBe('popup-token');

  acquireTokenSilent.mockRejectedValueOnce(new Error('network'));
  await expect(source()()).rejects.toThrow('network');
});
