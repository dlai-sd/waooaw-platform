import { redirect } from 'next/navigation';
import { AzureKeyVaultSecrets } from '@/components/admin/AzureKeyVaultSecrets';
import { AzureKeyVaultWriter } from '@/components/admin/AzureKeyVaultWriter';
import { keyVaultAdminEmail, keyVaultTarget } from '@/lib/key-vault-admin';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { getServerAccessToken } from '@/lib/server-auth';

export default async function AzureKeyVaultPage() {
  const accessToken = await getServerAccessToken();
  // The platform Founder grant decides who may open this page; the Azure sign-in still restricts who may write.
  if (!accessToken) redirect('/home');
  if (!(await resolvePlatformAccess(accessToken)).founder) redirect('/403');
  const target = keyVaultTarget();
  if (!target) {
    return (
      <section className="portal-page" aria-labelledby="key-vault-title">
        <header className="portal-heading">
          <p className="eyebrow">Azure administration</p>
          <h1 id="key-vault-title">Azure Key Vault unavailable</h1>
          <p>This deployment has no approved Key Vault target.</p>
        </header>
      </section>
    );
  }
  return (
    <section className="portal-page" aria-labelledby="key-vault-title">
      <header className="portal-heading">
        <p className="eyebrow">Azure administration</p>
        <h1 id="key-vault-title">Azure Key Vault</h1>
        <p>
          Add or overwrite a secret, see which secrets exist and when they changed, and show a value when it is needed.
        </p>
      </header>
      <AzureKeyVaultWriter
        adminEmail={keyVaultAdminEmail()}
        clientId={target.clientId}
        environment={target.environment}
        tenantId={target.tenantId}
        vaultHost={new URL(target.vaultUrl).host}
      />
      <AzureKeyVaultSecrets adminEmail={keyVaultAdminEmail()} clientId={target.clientId} tenantId={target.tenantId} />
    </section>
  );
}
