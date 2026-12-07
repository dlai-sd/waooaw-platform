// Implements: work-contracts/WC-099-demo-customer-journey-and-application-shell-remediation.md §5.4 Authenticated Application Shell
// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R001, WC200-R003
// Constitutional basis: C-001 (Human Override), C-059 (Implementation Traceability)

import { AnnouncementBar } from '@/components/public/AnnouncementBar';
import { PublicFooter } from '@/components/public/PublicFooter';
import { siteConfig } from '@/config/site';
import type { Messages } from '@/lib/i18n';
import type { SkinId } from '@/lib/skin';
import type { CSSProperties, ReactNode } from 'react';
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
  navigationOpener,
  reduceMotion = false,
  skin,
  skinStyle,
  workTools,
  modelPicker,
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
  navigationOpener?: ReactNode;
  /** WC200: the skin and the customer's palette apply to the signed-in customer shell only. */
  reduceMotion?: boolean;
  skin?: SkinId;
  skinStyle?: CSSProperties;
  workTools?: ReactNode;
  modelPicker?: ReactNode;
  variant: ShellVariant;
}) {
  const publicLinks = siteConfig.publicNavigation;
  const hasTopBar = variant === 'auth';
  // Signed-in pages get one fixed bar along the top edge for the logo and the account control, so neither floats over
  // the page or the conversation panel. Room is left in it for more items.
  const hasAppBar = variant === 'customer' || variant === 'founder';
  return (
    <>
      <div
        className={`app-shell app-shell-${variant}${variant === 'public' ? ' pm-shell' : ''}`}
        data-reduce-motion={variant === 'customer' && skin && reduceMotion ? 'true' : undefined}
        data-skin={variant === 'customer' ? skin : undefined}
        style={variant === 'customer' && skin ? skinStyle : undefined}
      >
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
        {hasAppBar ? (
          <header className="app-topbar">
            <div className="app-topbar-start">
              <Brand compact />
              {navigationOpener}
            </div>
            {workTools}
            <div className="app-topbar-end">
              {modelPicker}
              {stopControl}
              {applicationControls}
            </div>
          </header>
        ) : null}
        {sideNavigation}
        {hasAppBar ? null : applicationControls}
        <main className="main-content" id="main-content" tabIndex={-1}>
          {children}
        </main>
        {conversationWorkspace}
        {variant === 'public' ? <PublicFooter /> : null}
        {hasAppBar ? null : stopControl}
        {bottomNavigation}
      </div>
    </>
  );
}
