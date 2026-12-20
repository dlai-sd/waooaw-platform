// Implements: work-contracts/WC-099-demo-customer-journey-and-application-shell-remediation.md §5.4 Authenticated Application Shell
// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R001, WC200-R003
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R001
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001, WC202-R003
// Constitutional basis: C-001 (Human Override), C-059 (Implementation Traceability)

import { AnnouncementBar } from '@/components/public/AnnouncementBar';
import { PublicFooter } from '@/components/public/PublicFooter';
import { siteConfig } from '@/config/site';
import type { Messages } from '@/lib/i18n';
import type { PageMeta } from '@/lib/page-registry';
import { defaultLayout, type Density, type Layout, type SkinId } from '@/lib/skin';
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
  frameMeta,
  headerStatus,
  layout,
  layoutTools,
  messages,
  sideNavigation,
  stopControl,
  navigationOpener,
  density,
  motionChoice = false,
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
  /** WC221 S-07: the page's title and one-line description, shown in the top frame in place of the in-page heading. */
  frameMeta?: PageMeta | null;
  headerStatus?: ReactNode;
  /** WC202: the person's dock, edit style, voice and section choices. Each shows as one attribute of the shell. */
  layout?: Partial<Layout>;
  layoutTools?: ReactNode;
  messages: Messages;
  sideNavigation?: ReactNode;
  stopControl?: ReactNode;
  navigationOpener?: ReactNode;
  /** WC201: the skin, palette, density and motion choice apply to every signed-in shell, and to no other. */
  density?: Density;
  motionChoice?: boolean;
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
  // Every signed-in shell is skinned and no other. The attribute is the one mark every skin rule is scoped by.
  const skinned = hasAppBar;
  const chosen = { ...defaultLayout, ...layout };
  const framed = hasAppBar && frameMeta ? frameMeta : null;
  return (
    <>
      <div
        className={`app-shell app-shell-${variant}${variant === 'public' ? ' pm-shell' : ''}${framed ? ' has-frame-title' : ''}`}
        data-density={skinned ? density : undefined}
        data-dock={skinned ? chosen.dock : undefined}
        data-edit={skinned ? chosen.edit : undefined}
        data-motion-choice={skinned && motionChoice ? 'reduce' : undefined}
        data-reduce-motion={skinned && skin && reduceMotion ? 'true' : undefined}
        data-sections={skinned ? chosen.sections : undefined}
        data-skin={skinned ? skin : undefined}
        data-voice={skinned ? chosen.voice : undefined}
        style={skinned && skin ? skinStyle : undefined}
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
              {framed ? (
                <div className="app-frame-title">
                  <h1>{framed.title}</h1>
                  <p>{framed.description}</p>
                </div>
              ) : null}
            </div>
            {workTools}
            <div className="app-topbar-end">
              {layoutTools}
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
