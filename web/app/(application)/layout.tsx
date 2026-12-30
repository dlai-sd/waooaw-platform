// Implements: architecture/reference/ux/hybrid-application-shell.md §Route and Layout Ownership
// Implements: work-contracts/WC-105-auth-ui-runtime-defect-repair.md WC105-R002, WC105-R013, WC105-R017
// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C2-05
// Implements: work-contracts/WC-148-founder-provider-credential-registry-screen.md WC148-R006
// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R001, WC200-R003
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R001
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { ProtectedAppShell } from '@/components/shell/ProtectedAppShell';
import { ExperienceFlagsProvider } from '@/components/experience/ExperienceFlagsProvider';
import { readExperienceFlags } from '@/lib/experience/flags';
import { StateView } from '@/components/system/StateView';
import type { WorkspaceLayoutPreferencesV1 } from '@/lib/api/generated/models/WorkspaceLayoutPreferencesV1';
import { getIdentitySession, getWorkspaceLayoutPreferences } from '@/lib/api/identity';
import { getRequestI18n } from '@/lib/i18n-server';
import { getRequestAppearance } from '@/lib/skin-server';
import { keyVaultTarget } from '@/lib/key-vault-admin';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { getServerAccessToken } from '@/lib/server-auth';
import { logServerFailure } from '@/lib/server-failure';
import { redirect } from 'next/navigation';
import type { ReactNode } from 'react';
import './workbench.css';
import './workbench-panel.css';
import './workbench-experience.css';
import '../skins.css';
import '../layout-parts.css';
import '../founder-pages.css';

// WC232: the activation switches are read per request (this layout is dynamic through the auth cookies) and handed to the shell and
// the dock; they choose presentation only, never authority.
export default async function ApplicationLayout({ children }: { children: ReactNode }) {
  const flags = readExperienceFlags();
  return <ExperienceFlagsProvider flags={flags}>{await ApplicationShellLayout({ children })}</ExperienceFlagsProvider>;
}

async function ApplicationShellLayout({ children }: { children: ReactNode }) {
  const accessToken = await getServerAccessToken();
  if (!accessToken) redirect('/login');
  const identity = await getIdentitySession(accessToken);
  if (identity.kind === 'expired' || identity.kind === 'unauthorized') redirect('/login');
  const { locale, messages } = await getRequestI18n();
  const appearance = await getRequestAppearance();
  if (identity.kind === 'step-up' || identity.kind === 'forbidden') {
    return (
      <ProtectedAppShell appearance={appearance} locale={locale} messages={messages} variant="customer">
        <StateView
          actionHref="/login"
          actionLabel={messages.retrySecureSignIn}
          kind="forbidden"
          title={messages.accessNotPermitted}
          description={messages.accessNotPermittedDescription}
        />
      </ProtectedAppShell>
    );
  }
  if (identity.kind === 'unavailable') {
    return (
      <ProtectedAppShell appearance={appearance} locale={locale} messages={messages} variant="customer">
        <StateView
          actionHref="/home"
          actionLabel={messages.tryAgain}
          kind="error"
          title={messages.globalErrorTitle}
          description={messages.globalErrorDescription}
        />
      </ProtectedAppShell>
    );
  }
  let workspaceLayout: WorkspaceLayoutPreferencesV1 | undefined;
  if (identity.kind === 'ready') {
    try {
      workspaceLayout = await getWorkspaceLayoutPreferences(accessToken);
    } catch (error) {
      logServerFailure('web.identity.workspace_layout_load_failed', error);
      return (
        <ProtectedAppShell
          appearance={appearance}
          locale={locale}
          messages={messages}
          variant="customer"
          identitySession={identity.session}
        >
          <StateView
            actionHref="/home"
            actionLabel={messages.tryAgain}
            kind="error"
            title={messages.globalErrorTitle}
            description={messages.workspacePreferencesUnavailable}
          />
        </ProtectedAppShell>
      );
    }
  }
  const platformAccess = await resolvePlatformAccess(accessToken);
  return (
    <ProtectedAppShell
      appearance={appearance}
      identitySession={identity.kind === 'ready' ? identity.session : undefined}
      founderSession={platformAccess.founder}
      locale={locale}
      messages={messages}
      workspaceLayout={workspaceLayout}
      showAccess={platformAccess.administrator}
      showKeyVaultAdmin={platformAccess.founder && keyVaultTarget() !== undefined}
      showOperations={platformAccess.founder || platformAccess.administrator}
      showPricingAdmin={platformAccess.administrator}
      showProviderAdmin={platformAccess.founder}
      variant="customer"
    >
      {children}
    </ProtectedAppShell>
  );
}
