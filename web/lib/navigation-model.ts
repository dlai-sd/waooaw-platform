// Implements: work-contracts/WC-171-agent-navigation-alerts-and-oversight.md WC171-R001, WC171-R002, WC171-R004
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-042, C-059, C-063

export type MenuIcon =
  | 'agents'
  | 'marketplace'
  | 'alerts'
  | 'settings'
  | 'operations'
  | 'vault'
  | 'pricing'
  | 'sales'
  | 'money'
  | 'providers'
  | 'agent-operation'
  | 'professionals'
  | 'access'
  | 'founder';

export type MenuLink = { id: string; href: string; label: string; icon: MenuIcon };

export const FOUNDER_HOME_HREF = '/founder';
export const STAFF_HOME_HREF = '/admin/operations';
export const CUSTOMER_HOME_HREF = '/home';
export const SALES_AND_MONEY_HREF = '/admin/sales-and-money';

export type PlatformLabels = { myAgents: string; marketplace: string; alerts: string; settings: string };

export type GrantFlags = {
  showAccess?: boolean;
  showKeyVaultAdmin?: boolean;
  showPricingAdmin?: boolean;
  showProviderAdmin?: boolean;
  showOperations?: boolean;
  // A Founder reaches Staff access through the Founder group, so the staff list does not repeat it.
  founder?: boolean;
};

// The global menu is the same for every customer and every agent: platform concerns only, never a staff link.
// A Founder session has no agents to hire or open, so My Agents and the Marketplace are left out of it. A Founder or a
// staff account that is not a customer has no customer settings, so Settings is left out of theirs too.
export function platformMenu(
  labels: PlatformLabels,
  options: { founder?: boolean; staffOnly?: boolean } = {}
): MenuLink[] {
  return [
    ...(options.founder
      ? []
      : [
          { id: 'agents', href: '/professionals/mine', label: labels.myAgents, icon: 'agents' as const },
          { id: 'marketplace', href: '/marketplace', label: labels.marketplace, icon: 'marketplace' as const },
        ]),
    { id: 'alerts', href: '/alerts', label: labels.alerts, icon: 'alerts' },
    ...(options.founder || options.staffOnly
      ? []
      : [{ id: 'settings', href: '/settings', label: labels.settings, icon: 'settings' as const }]),
  ];
}

// Staff tools live in their own group, shown only for the grants the Business Platform confirmed.
export function operationsMenu(flags: GrantFlags): MenuLink[] {
  return [
    ...(flags.showOperations
      ? [{ id: 'operations', href: '/admin/operations', label: 'Operations', icon: 'operations' as const }]
      : []),
    ...(flags.showPricingAdmin
      ? [{ id: 'pricing', href: '/admin/pricing', label: 'Pricing', icon: 'pricing' as const }]
      : []),
    ...(flags.showProviderAdmin
      ? [
          { id: 'sales-money', href: SALES_AND_MONEY_HREF, label: 'Sales and money', icon: 'money' as const },
          { id: 'providers', href: '/admin/providers', label: 'Providers', icon: 'providers' as const },
          {
            id: 'agent-operation',
            href: '/admin/agent-operation',
            label: 'Agent operation',
            icon: 'agent-operation' as const,
          },
          {
            id: 'professionals',
            href: '/admin/professionals',
            label: 'Professionals',
            icon: 'professionals' as const,
          },
        ]
      : []),
    ...(flags.showKeyVaultAdmin
      ? [{ id: 'vault', href: '/admin/azure-key-vault', label: 'Azure Key Vault', icon: 'vault' as const }]
      : []),
    ...(flags.showAccess && !flags.founder
      ? [{ id: 'access', href: '/access', label: 'Staff access', icon: 'access' as const }]
      : []),
  ];
}

export type MenuGroup = { id: string; title: string; links: MenuLink[] };

// One Founder menu, in one order, with a heading for each group. A page appears once; the pages that used to be a
// tab bar of their own (Sales, Money, Packages) are tabs of Sales and money and of Pricing.
export function founderMenuGroups(founderHome: string, options: { showKeyVaultAdmin?: boolean } = {}): MenuGroup[] {
  const showKeyVault = options.showKeyVaultAdmin ?? true;
  return [
    {
      id: 'overview',
      title: 'Overview',
      links: [{ id: 'founder', href: FOUNDER_HOME_HREF, label: founderHome, icon: 'founder' }],
    },
    {
      id: 'people',
      title: 'People and access',
      links: [{ id: 'access', href: '/founder/access', label: 'Staff access', icon: 'access' }],
    },
    {
      id: 'customers',
      title: 'Customers and money',
      links: [
        { id: 'sales-money', href: SALES_AND_MONEY_HREF, label: 'Sales and money', icon: 'money' },
        { id: 'trials', href: '/founder/trials', label: 'Trial economics', icon: 'sales' },
        { id: 'view-as', href: '/founder/view-as', label: 'View as customer', icon: 'founder' },
      ],
    },
    {
      id: 'pricing',
      title: 'Pricing and offers',
      links: [{ id: 'pricing', href: '/admin/pricing', label: 'Pricing', icon: 'pricing' }],
    },
    {
      id: 'agents',
      title: 'Agents and providers',
      links: [
        { id: 'professionals', href: '/admin/professionals', label: 'Professionals', icon: 'professionals' },
        { id: 'agent-operation', href: '/admin/agent-operation', label: 'Agent operation', icon: 'agent-operation' },
        { id: 'providers', href: '/admin/providers', label: 'Providers', icon: 'providers' },
      ],
    },
    {
      id: 'platform',
      title: 'Platform',
      links: [
        { id: 'switches', href: '/founder/switches', label: 'Feature switches', icon: 'settings' },
        {
          id: 'quality-thresholds',
          href: '/founder/quality-thresholds',
          label: 'Quality thresholds',
          icon: 'settings',
        },
        { id: 'operations', href: '/admin/operations', label: 'Operations', icon: 'operations' },
        ...(showKeyVault
          ? [{ id: 'vault', href: '/admin/azure-key-vault', label: 'Azure Key Vault', icon: 'vault' as const }]
          : []),
      ],
    },
  ];
}

export function founderMenu(founderHome: string, options: { showKeyVaultAdmin?: boolean } = {}): MenuLink[] {
  return founderMenuGroups(founderHome, options).flatMap((group) => group.links);
}

type AccessSummary = { founder: boolean; administrator: boolean };

// Where a person lands after signing in when nothing more specific was asked for: the Founder on Founder home, a staff
// account that is not a customer on Operations, everyone else on the customer start page.
export function landingFor(access: AccessSummary, options: { registeredCustomer?: boolean } = {}): string {
  if (access.founder) return FOUNDER_HOME_HREF;
  if (access.administrator && options.registeredCustomer === false) return STAFF_HOME_HREF;
  return CUSTOMER_HOME_HREF;
}

// The context menu of a chosen agent: the same platform surfaces, in the same order and words, for every agent.
export const FIXED_SURFACES = [
  'overview',
  'plan',
  'decisions',
  'work',
  'results',
  'usage',
  'alerts',
  'rights',
] as const;
export type FixedSurfaceId = (typeof FIXED_SURFACES)[number];

// Every tab the workbench had before WC-171 still opens, so no function is lost.
export const LEGACY_TOOL_SURFACE = {
  overview: 'overview',
  goals: 'plan',
  capabilities: 'usage',
  decisions: 'decisions',
  monitor: 'results',
  work: 'work',
  wallet: 'usage',
  evidence: 'rights',
} as const satisfies Record<string, FixedSurfaceId>;

export type DeclaredEntry = {
  entryId: string;
  labelKey: string;
  label: string;
  icon: string;
  order: number;
  surfaceKind: string;
  target?: string | null;
  blocks: string[];
  available: boolean;
};

export type ContextSurface = { id: string; kind: 'fixed' | 'declared' };

export function declaredSurfaceId(entryId: string): string {
  return `entry-${entryId.toLowerCase().replaceAll('_', '-')}`;
}

export function contextSurfaces(declared: readonly DeclaredEntry[] | undefined): ContextSurface[] {
  return [
    ...FIXED_SURFACES.map((id) => ({ id, kind: 'fixed' as const })),
    ...[...(declared ?? [])]
      .sort((left, right) => left.order - right.order || left.entryId.localeCompare(right.entryId))
      .map((entry) => ({ id: declaredSurfaceId(entry.entryId), kind: 'declared' as const })),
  ];
}

// A deep link names a surface; an unknown or unavailable one falls back to the overview instead of an empty screen.
export function resolveSurface(
  requested: string | null | undefined,
  declared: readonly DeclaredEntry[] | undefined
): string {
  if (!requested) return 'overview';
  const surfaces = contextSurfaces(declared);
  if (!surfaces.some((surface) => surface.id === requested)) return 'overview';
  const entry = (declared ?? []).find((item) => declaredSurfaceId(item.entryId) === requested);
  return entry && !entry.available ? 'overview' : requested;
}
