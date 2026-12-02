'use client';

// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R003
// Constitutional basis: C-023, C-059, C-063

import { InteractionRequiredAuthError, PublicClientApplication } from '@azure/msal-browser';

const vaultScopes = ['https://vault.azure.net/user_impersonation'];

export type AzureVaultSignIn = { adminEmail: string; clientId: string; tenantId: string };

// The authorized administrator's own Azure token for Key Vault: the same sign-in the write form uses, kept in memory only.
export function azureVaultTokenSource({ adminEmail, clientId, tenantId }: AzureVaultSignIn) {
  let client: PublicClientApplication | undefined;
  return async function token(): Promise<string> {
    client ??= new PublicClientApplication({
      auth: {
        clientId,
        authority: `https://login.microsoftonline.com/${tenantId}`,
        redirectUri: `${window.location.origin}/admin/azure-key-vault`,
      },
      cache: { cacheLocation: 'memoryStorage' },
    });
    await client.initialize();
    let account = client.getAllAccounts().find((candidate) => candidate.username.toLowerCase() === adminEmail);
    if (!account) account = (await client.loginPopup({ scopes: vaultScopes, loginHint: adminEmail })).account;
    try {
      return (await client.acquireTokenSilent({ account, scopes: vaultScopes })).accessToken;
    } catch (error) {
      if (!(error instanceof InteractionRequiredAuthError)) throw error;
      return (await client.acquireTokenPopup({ account, scopes: vaultScopes })).accessToken;
    }
  };
}
