// Implements: architecture/reference/ux/hybrid-application-shell.md §Route and Layout Ownership
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R001
// Constitutional basis: C-059 (Implementation Traceability), C-065 (Separation of Duties)

import { getServerSession } from 'next-auth';
import { redirect } from 'next/navigation';
import type { ReactNode } from 'react';
import { ProtectedAppShell } from '@/components/shell/ProtectedAppShell';
import { authOptions } from '@/lib/auth';
import { getRequestI18n } from '@/lib/i18n-server';
import { getRequestAppearance } from '@/lib/skin-server';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { getServerAccessToken } from '@/lib/server-auth';
import '../skins.css';
import '../layout-parts.css';
import '../founder-pages.css';

export default async function FounderLayout({ children }: { children: ReactNode }) {
  const session = await getServerSession(authOptions);
  if (!session?.authenticated) redirect('/login');
  // The Business Platform decides who is the Founder; a token that only claims it is not enough.
  const access = await resolvePlatformAccess(await getServerAccessToken());
  if (!access.founder) redirect('/403');
  const { messages } = await getRequestI18n();
  const appearance = await getRequestAppearance();
  return (
    <ProtectedAppShell appearance={appearance} messages={messages} variant="founder">
      {children}
    </ProtectedAppShell>
  );
}
