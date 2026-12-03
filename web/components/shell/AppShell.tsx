// Implements: work-contracts/WC-099-demo-customer-journey-and-application-shell-remediation.md §5.4 Authenticated Application Shell
// Constitutional basis: C-001 (Human Override), C-059 (Implementation Traceability)

import { AnnouncementBar } from '@/components/public/AnnouncementBar';
import { PublicFooter } from '@/components/public/PublicFooter';
import { siteConfig } from '@/config/site';
import type { Messages } from '@/lib/i18n';
import type { ReactNode } from 'react';
import { Brand } from './Brand';
import { ExperienceControls } from './ExperienceControls';
import { PublicHeader } from './PublicHeader';

type ShellVariant = 'public' | 'auth' | 'customer' | 'founder';

export function AppShell({
  announcementDismissed = false,
  applicationControls,
  bottomNavigation,
  children,
  conversationWorkspace,
  headerStatus,
  messages,
  sideNavigation,
  stopControl,
  variant,
}: {
  announcementDismissed?: boolean;
  applicationControls?: ReactNode;
  bottomNavigation?: ReactNode;
  children: ReactNode;
  conversationWorkspace?: ReactNode;
  headerStatus?: ReactNode;
  messages: Messages;
  sideNavigation?: ReactNode;
  stopControl?: ReactNode;
  variant: ShellVariant;
}) {
  const publicLinks = siteConfig.publicNavigation;
  const hasTopBar = variant === 'auth';
  return (
    <>
      <div className={`app-shell app-shell-${variant}${variant === 'public' ? ' pm-shell' : ''}`}>
        <a className="skip-link" href="#main-content">
          {messages.skipToContent}
        </a>
        {variant === 'public' ? (
          <AnnouncementBar announcement={siteConfig.announcement} initiallyDismissed={announcementDismissed} />
        ) : null}
        {variant === 'public' ? <PublicHeader links={publicLinks} messages={messages} /> : null}
        {hasTopBar ? (
          <header className="top-bar">
            <Brand />
            <div className="top-actions">
              <ExperienceControls messages={messages} />
              {headerStatus}
            </div>
          </header>
        ) : null}
        {sideNavigation}
        {applicationControls}
        <main className="main-content" id="main-content" tabIndex={-1}>
          {children}
        </main>
        {conversationWorkspace}
        {variant === 'public' ? <PublicFooter /> : null}
        {stopControl}
        {bottomNavigation}
      </div>
    </>
  );
}
