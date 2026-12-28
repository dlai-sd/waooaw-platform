'use client';

// Implements: work-contracts/WC-099-demo-customer-journey-and-application-shell-remediation.md §5.4 Authenticated Application Shell
// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C2-05
// Implements: work-contracts/WC-148-founder-provider-credential-registry-screen.md WC148-R006
// Implements: work-contracts/WC-149-paid-provider-consumption-and-customer-account-connection.md WC149-R010
// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R001, WC200-R003
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R001, WC201-R002
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001, WC202-R003, WC202-R006
// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R006
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001 (Human Override), C-059 (Implementation Traceability)
// Constitutional basis: C-059, C-063, C-101

import {
  Activity,
  BadgeCheck,
  Bell,
  Bot,
  ChevronLeft,
  CircleUserRound,
  CreditCard,
  KeyRound,
  Landmark,
  Menu,
  ReceiptText,
  Settings,
  ShieldCheck,
  SlidersHorizontal,
  Store,
  Tag,
  UserCheck,
  UserRound,
  Vault,
  type LucideIcon,
} from 'lucide-react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { AccountSwitchCommand, SignOutCommand } from '@/components/auth/SignOutCommand';
import { SessionValidityGuard } from '@/components/auth/SessionValidityGuard';
import { PanelSlotsProvider } from '@/components/conversation/PanelSlots';
import { PersistentConversationDock } from '@/components/conversation/PersistentConversationDock';
import type { IdentitySession } from '@/lib/api/generated/models/IdentitySession';
import type { WorkspaceLayoutPreferencesV1 } from '@/lib/api/generated/models/WorkspaceLayoutPreferencesV1';
import type { Messages } from '@/lib/i18n';
import { portalMessages } from '@/lib/portal-i18n';
import { pageCopy } from '@/lib/page-i18n';
import type { SupportedLocale } from '@/lib/preferences';
import { recordAuthTransition } from '@/lib/auth-transition';
import { founderMenuGroups, operationsMenu, platformMenu, type MenuIcon, type MenuLink } from '@/lib/navigation-model';
import { documentTitleFor, pageMeta } from '@/lib/page-registry';
import type { Density, Palette, SkinId, Layout } from '@/lib/skin';
import { AppShell } from './AppShell';
import { AppearanceSync } from './AppearanceSync';
import { DocumentTitle } from './DocumentTitle';
import { ExperienceControls } from './ExperienceControls';
import { GuideStrip } from './GuideStrip';
import { LayoutChoiceProvider } from './LayoutChoice';
import { LayoutToggles } from './LayoutToggles';
import { RouteAwareEmergencyStop } from './RouteAwareEmergencyStop';
import { RouteAwareAskForHelp } from './RouteAwareAskForHelp';
import { LookAndFeelMenu } from './SkinControls';
import { ModelPicker } from './ModelPicker';
import { ViewAsBanner } from './ViewAsBanner';
import { WorkbenchTools } from './WorkbenchTools';

export interface ShellAppearance {
  density?: Density;
  layout?: Partial<Layout>;
  palette: Palette;
  reduceMotion?: boolean;
  skin: SkinId;
  style: Record<string, string>;
}

export interface StopContext {
  contractId: string;
  activeSessionIds: string[];
}

type ProtectedVariant = 'customer' | 'founder';

const menuIcons: Record<MenuIcon, LucideIcon> = {
  agents: Bot,
  marketplace: Store,
  alerts: Bell,
  settings: Settings,
  operations: Activity,
  vault: Vault,
  pricing: Tag,
  sales: ReceiptText,
  money: Landmark,
  providers: KeyRound,
  'agent-operation': SlidersHorizontal,
  professionals: BadgeCheck,
  access: UserCheck,
  founder: ShieldCheck,
};

export function ProtectedAppShell({
  appearance,
  children,
  founderSession = false,
  identitySession,
  locale = 'en',
  messages,
  showAccess = false,
  showKeyVaultAdmin = false,
  showOperations = false,
  showPricingAdmin = false,
  showProviderAdmin = false,
  stopContext,
  variant,
  workspaceLayout,
}: {
  /** WC201: the person's skin, palette, density and motion choice, read from cookies by the server layout. Without it no skin applies. */
  appearance?: ShellAppearance;
  children: ReactNode;
  /** A Founder session: the customer-only menu entries (My Agents, Marketplace) are not shown. */
  founderSession?: boolean;
  identitySession?: IdentitySession;
  locale?: SupportedLocale;
  messages: Messages;
  showAccess?: boolean;
  showKeyVaultAdmin?: boolean;
  showOperations?: boolean;
  showPricingAdmin?: boolean;
  showProviderAdmin?: boolean;
  stopContext?: StopContext;
  variant: ProtectedVariant;
  workspaceLayout?: WorkspaceLayoutPreferencesV1;
}) {
  const pathname = usePathname();
  const words = pageCopy(locale);
  // WC197-R003: hidden until the customer opens it. The stored VISIBLE is only the server default (nothing writes it),
  // so the choice that counts is the one this browser saved when the customer last opened or hid the navigation.
  const [navigationExpanded, setNavigationExpanded] = useState(false);
  useEffect(() => {
    if (localStorage.getItem('waooaw:navigation-expanded') === 'true') setNavigationExpanded(true);
  }, []);
  const navigationOpener = useRef<HTMLButtonElement>(null);
  const navigationHide = useRef<HTMLButtonElement>(null);
  // The navigation is hidden until it is asked for; focus follows the control that changed it.
  const moveFocus = useRef<'opener' | 'hide' | null>(null);
  const accountDrawer = useRef<HTMLDetailsElement>(null);
  const accountToggle = useRef<HTMLElement>(null);
  const portal = portalMessages[locale];
  const registeredCustomer = identitySession !== undefined;
  const frameMeta = pageMeta(pathname ?? '');
  // A Founder, in either shell, gets the one Founder menu; a staff account that is not a customer has no customer settings.
  const founderMenuShown = variant === 'founder' || founderSession;
  const staffOnly =
    variant === 'customer' &&
    !founderSession &&
    !registeredCustomer &&
    (showAccess || showOperations || showPricingAdmin || showProviderAdmin);
  // One global menu for every customer and agent; staff tools sit in their own group and never in the customer list.
  const links: MenuLink[] = platformMenu(
    {
      myAgents: portal.myAgents,
      marketplace: portal.marketplace,
      alerts: portal.alerts,
      settings: messages.settings,
    },
    { founder: founderMenuShown, staffOnly }
  );
  // The Founder holds every staff tool, so the one Founder menu reaches all of them, in groups.
  const founderGroups = founderMenuShown
    ? founderMenuGroups(messages.founderHome, { showKeyVaultAdmin: variant === 'founder' ? true : showKeyVaultAdmin })
    : [];
  const operationsLinks: MenuLink[] = founderMenuShown
    ? []
    : operationsMenu({
        showAccess,
        showKeyVaultAdmin,
        showOperations,
        showPricingAdmin,
        showProviderAdmin,
      });
  useEffect(() => {
    if (identitySession) recordAuthTransition('SESSION_RESOLVED');
  }, [identitySession]);
  useEffect(() => {
    if (!navigationExpanded) return;
    function collapse(event: KeyboardEvent) {
      if (event.key !== 'Escape') return;
      moveFocus.current = 'opener';
      setNavigationExpanded(false);
      localStorage.setItem('waooaw:navigation-expanded', 'false');
    }
    window.addEventListener('keydown', collapse);
    return () => window.removeEventListener('keydown', collapse);
  }, [navigationExpanded]);
  useEffect(() => {
    const target = moveFocus.current;
    if (!target) return;
    moveFocus.current = null;
    (target === 'opener' ? navigationOpener : navigationHide).current?.focus();
  }, [navigationExpanded]);
  // The shell stays mounted across page changes, so an open Account menu has to be closed when the route changes.
  useEffect(() => {
    if (!pathname) return;
    if (accountDrawer.current) accountDrawer.current.open = false;
  }, [pathname]);
  useEffect(() => {
    function dismissAccountDrawer(event: PointerEvent) {
      const drawer = accountDrawer.current;
      if (drawer?.open && event.target instanceof Node && !drawer.contains(event.target)) drawer.open = false;
    }
    function closeAccountDrawer(event: KeyboardEvent) {
      const drawer = accountDrawer.current;
      if (event.key !== 'Escape' || !drawer?.open) return;
      drawer.open = false;
      accountToggle.current?.focus();
    }
    document.addEventListener('pointerdown', dismissAccountDrawer);
    window.addEventListener('keydown', closeAccountDrawer);
    return () => {
      document.removeEventListener('pointerdown', dismissAccountDrawer);
      window.removeEventListener('keydown', closeAccountDrawer);
    };
  }, []);

  function toggleNavigation() {
    moveFocus.current = navigationExpanded ? 'opener' : 'hide';
    setNavigationExpanded((expanded) => {
      localStorage.setItem('waooaw:navigation-expanded', String(!expanded));
      return !expanded;
    });
  }
  const isCurrent = (href: string) => pathname === href || pathname.startsWith(`${href}/`);
  const closeAccountMenu = () => {
    if (accountDrawer.current) accountDrawer.current.open = false;
  };
  // The Founder shell has the same account drawer, with the same sign-out; Profile and Billing are customer pages.
  const accountControl = (
    <details className="account-drawer" ref={accountDrawer}>
      <summary className="icon-command" aria-label={words.shellAccount} ref={accountToggle}>
        <CircleUserRound aria-hidden="true" size={20} />
      </summary>
      <div>
        <p className="section-label">{words.shellAccount}</p>
        {variant === 'customer' ? (
          <>
            {identitySession ? (
              <p className="account-assurance">
                <ShieldCheck aria-hidden="true" size={17} />
                {words.shellAccountSecurity} {portal.verified}
              </p>
            ) : null}
            <Link aria-current={isCurrent('/profile') ? 'page' : undefined} href="/profile" onClick={closeAccountMenu}>
              <UserRound aria-hidden="true" size={18} />
              {words.shellProfile}
            </Link>
            <Link aria-current={isCurrent('/billing') ? 'page' : undefined} href="/billing" onClick={closeAccountMenu}>
              <CreditCard aria-hidden="true" size={18} />
              {words.shellBilling}
            </Link>
            {showAccess && !founderSession ? (
              <Link aria-current={isCurrent('/access') ? 'page' : undefined} href="/access" onClick={closeAccountMenu}>
                <UserCheck aria-hidden="true" size={18} />
                {words.shellStaffAccess}
              </Link>
            ) : null}
          </>
        ) : null}
        <AccountSwitchCommand label={words.shellSwitchAccount} />
        <SignOutCommand label={words.shellSignOut} />
      </div>
    </details>
  );

  function renderLinks(items: MenuLink[]) {
    return items.map(({ id, href, label, icon }) => {
      const Icon = menuIcons[icon];
      return (
        <Link
          aria-current={isCurrent(href) ? 'page' : undefined}
          key={id}
          href={href}
          onClick={() => {
            if (window.matchMedia('(max-width: 899px)').matches) setNavigationExpanded(false);
          }}
          title={navigationExpanded ? undefined : label}
        >
          <Icon aria-hidden="true" size={20} />
          <span>{label}</span>
        </Link>
      );
    });
  }

  const sideNavigation = (
    <aside className="side-navigation" data-expanded={navigationExpanded} id="customer-navigation">
      <div className="rail-brand">
        {navigationExpanded ? (
          <button
            aria-controls="customer-navigation"
            aria-expanded="true"
            aria-label={words.shellCollapse}
            className="icon-command navigation-toggle"
            onClick={toggleNavigation}
            ref={navigationHide}
            type="button"
          >
            <ChevronLeft aria-hidden="true" size={20} />
          </button>
        ) : null}
      </div>
      <nav aria-label={founderMenuShown ? words.shellPlatform : messages.customerNavigation}>{renderLinks(links)}</nav>
      {founderGroups.length > 0 ? (
        <nav aria-label={messages.founderNavigation} className="operations-navigation founder-navigation">
          {founderGroups.map((group) => (
            <div className="navigation-group" key={group.id}>
              <p className="section-label">{group.title}</p>
              {renderLinks(group.links)}
            </div>
          ))}
        </nav>
      ) : null}
      {operationsLinks.length > 0 ? (
        <nav aria-label={words.shellOperations} className="operations-navigation">
          <p className="section-label">{words.shellOperations}</p>
          {renderLinks(operationsLinks)}
        </nav>
      ) : null}
      {appearance ? (
        <LookAndFeelMenu
          initial={{
            density: appearance.density,
            layout: appearance.layout,
            palette: appearance.palette,
            reduceMotion: appearance.reduceMotion,
            skin: appearance.skin,
          }}
          messages={messages}
        />
      ) : (
        <ExperienceControls messages={messages} />
      )}
    </aside>
  );
  // WC197-R003: the navigation is hidden by default. Three lines in the top bar open it; the arrow inside it hides it again.
  const opener = navigationExpanded ? null : (
    <button
      aria-controls="customer-navigation"
      aria-expanded="false"
      aria-label={words.shellExpand}
      className="icon-command navigation-opener"
      onClick={toggleNavigation}
      ref={navigationOpener}
      type="button"
    >
      <Menu aria-hidden="true" size={22} />
    </button>
  );
  const bottomNavigation = (
    <nav
      className={`bottom-navigation bottom-navigation-${variant}`}
      aria-label={variant === 'founder' ? messages.founderNavigation : messages.customerMobileNavigation}
    >
      {variant === 'founder' ? (
        <>
          <Link href="/founder">
            <ShieldCheck aria-hidden="true" size={21} />
            <span>{messages.founderHome}</span>
          </Link>
          <Link href="/alerts">
            <Bell aria-hidden="true" size={21} />
            <span>{portal.alerts}</span>
          </Link>
          <button
            aria-controls="customer-navigation"
            aria-expanded={navigationExpanded}
            className="bottom-menu-command"
            onClick={toggleNavigation}
            type="button"
          >
            <Menu aria-hidden="true" size={21} />
            <span>{words.shellMenu}</span>
          </button>
        </>
      ) : (
        <>
          {founderSession ? null : (
            <>
              <Link href="/professionals/mine">
                <Bot aria-hidden="true" size={21} />
                <span>{portal.myAgents}</span>
              </Link>
              <Link href="/marketplace">
                <Store aria-hidden="true" size={21} />
                <span>{portal.marketplace}</span>
              </Link>
            </>
          )}
          <Link href="/alerts">
            <Bell aria-hidden="true" size={21} />
            <span>{portal.alerts}</span>
          </Link>
          <button
            aria-controls="customer-navigation"
            aria-expanded={navigationExpanded}
            className="bottom-menu-command"
            onClick={toggleNavigation}
            type="button"
          >
            <Menu aria-hidden="true" size={21} />
            <span>{words.shellMenu}</span>
          </button>
        </>
      )}
    </nav>
  );

  return (
    <LayoutChoiceProvider initial={appearance?.layout}>
      <PanelSlotsProvider>
        {identitySession ? <SessionValidityGuard /> : null}
        <AppShell
          applicationControls={
            <div className="application-controls">
              {variant === 'founder' ? (
                <span className="role-label">
                  <ShieldCheck aria-hidden="true" size={17} /> {messages.founder}
                </span>
              ) : null}
              {accountControl}
            </div>
          }
          bottomNavigation={bottomNavigation}
          conversationWorkspace={
            variant === 'customer' && registeredCustomer ? (
              <PersistentConversationDock
                conversationWidthPercent={workspaceLayout?.conversationWidthPercent}
                locale={locale}
                reduceMotion={workspaceLayout?.reduceMotion}
              />
            ) : null
          }
          messages={messages}
          navigationOpener={opener}
          sideNavigation={sideNavigation}
          stopControl={
            <>
              <RouteAwareEmergencyStop stopContext={stopContext} />
              <RouteAwareAskForHelp />
            </>
          }
          modelPicker={variant === 'customer' && registeredCustomer ? <ModelPicker /> : null}
          density={appearance?.density}
          frameMeta={frameMeta}
          layout={appearance?.layout}
          layoutTools={variant === 'customer' && registeredCustomer ? <LayoutToggles messages={messages} /> : null}
          motionChoice={appearance?.reduceMotion}
          reduceMotion={workspaceLayout?.reduceMotion}
          skin={appearance?.skin}
          skinStyle={appearance?.style}
          workTools={variant === 'customer' ? <WorkbenchTools /> : null}
          variant={variant}
        >
          {appearance ? <AppearanceSync messages={messages} /> : null}
          {variant === 'customer' && founderSession ? <ViewAsBanner /> : null}
          <DocumentTitle title={documentTitleFor(pathname ?? '')} />
          {appearance ? <GuideStrip messages={messages} /> : null}
          {children}
        </AppShell>
      </PanelSlotsProvider>
    </LayoutChoiceProvider>
  );
}
