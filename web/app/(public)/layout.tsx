// Implements: architecture/reference/ux/hybrid-application-shell.md §Route and Layout Ownership
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import type { ReactNode } from 'react';
import { cookies } from 'next/headers';
import { announcementCookieName } from '@/lib/announcement';
import { AcquisitionController } from '@/components/public/AcquisitionController';
import { ConsentController } from '@/components/public/ConsentController';
import { AppShell } from '@/components/shell/AppShell';
import { siteConfig } from '@/config/site';
import { consentCookieName, parseConsentCookie } from '@/lib/consent';
import { getRequestI18n } from '@/lib/i18n-server';
import './public-home.css';

export default async function PublicLayout({ children }: { children: ReactNode }) {
  const { messages } = await getRequestI18n();
  const cookieStore = await cookies();
  // Both remembered choices are read on the server so the bars are drawn in their final state and nothing moves.
  const announcementDismissed =
    decodeURIComponent(cookieStore.get(announcementCookieName)?.value ?? '') === siteConfig.announcement.revision;
  const consentCookie = cookieStore.get(consentCookieName);
  const consentSaved =
    parseConsentCookie(consentCookie ? `${consentCookieName}=${consentCookie.value}` : null) !== null;
  return (
    <>
      <AppShell announcementDismissed={announcementDismissed} messages={messages} variant="public">
        {children}
      </AppShell>
      <ConsentController initiallySaved={consentSaved} />
      <AcquisitionController />
    </>
  );
}
