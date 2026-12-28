// Implements: work-contracts/WC-221-ai-native-trial-recovery.md S-07, A-01
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-042 (Vocabulary Mandate), C-059 (Implementation Traceability), C-063

export type PageMeta = { title: string; description: string };
export type PageRegistryEntry = PageMeta & { route: string };

export const PAGE_DESCRIPTION_LIMIT = 60;
export const DOCUMENT_TITLE_SUFFIX = 'WAOOAW';

// One title and one short line for every signed-in page. The application's top frame shows them and the tab title is
// built from them. A route written as [name] stands for one changing segment of the address.
export const pageRegistry: readonly PageRegistryEntry[] = [
  { route: '/home', title: 'Home', description: 'Taking you to your agents.' },
  { route: '/marketplace', title: 'Marketplace', description: 'Find a professional who fits what you need.' },
  { route: '/marketplace/[slug]', title: 'Professional', description: 'See what this professional does for you.' },
  { route: '/professionals/mine', title: 'My agents', description: 'Your team and what each agent is doing now.' },
  {
    route: '/relationships/[id]',
    title: 'Agent details',
    description: 'Setup, work and the next decision for this agent.',
  },
  {
    route: '/relationships/[id]/native',
    title: 'Our professional at work',
    description: 'We learn your business together on this board.',
  },
  {
    route: '/relationships/[id]/memory',
    title: 'What I remember',
    description: 'What I remember about your business; correct or forget it.',
  },
  {
    route: '/relationships/[id]/corrections',
    title: 'What I corrected',
    description: 'The figures I corrected, why, and whether I told you.',
  },
  { route: '/alerts', title: 'Alerts', description: 'What needs your attention now.' },
  { route: '/settings', title: 'Settings', description: 'Language, look and feel, and your preferences.' },
  { route: '/profile', title: 'Profile', description: 'Your name, contact details and business.' },
  { route: '/billing', title: 'Billing', description: 'Invoices, payments and your billing details.' },
  { route: '/connections', title: 'Connections', description: 'The accounts your agents use to work for you.' },
  { route: '/employment-contract', title: 'Employment contract', description: 'Review the terms before you continue.' },
  { route: '/access', title: 'Staff access', description: 'Ask for a staff role, or decide on requests.' },
  { route: '/founder', title: 'Founder home', description: 'What needs you today, in one place.' },
  { route: '/founder/access', title: 'Staff access', description: 'Who may act as staff, and who is waiting.' },
  {
    route: '/founder/switches',
    title: 'Feature switches',
    description: 'Turn features on or off. Every change is recorded.',
  },
  {
    route: '/founder/quality-thresholds',
    title: 'Quality thresholds',
    description: 'How good a professional must be. Every change is recorded.',
  },
  { route: '/founder/trials', title: 'Trial economics', description: 'What trials cost and what they bring in.' },
  {
    route: '/founder/view-as',
    title: 'View as customer',
    description: 'See what one customer sees. Read only, 15 minutes.',
  },
  {
    route: '/admin/sales-and-money',
    title: 'Sales and money',
    description: 'Hires, payments, refunds and the real-money switch.',
  },
  {
    route: '/admin/sales-and-money/money',
    title: 'Sales and money',
    description: 'Hires, payments, refunds and the real-money switch.',
  },
  {
    route: '/admin/sales',
    title: 'Sales and money',
    description: 'Hires, payments, refunds and the real-money switch.',
  },
  {
    route: '/admin/money',
    title: 'Sales and money',
    description: 'Hires, payments, refunds and the real-money switch.',
  },
  { route: '/admin/sales/[id]', title: 'Hire', description: 'One hire, its invoices and what happened to it.' },
  { route: '/admin/pricing', title: 'Pricing', description: 'What is waiting, margin, and the safety actions.' },
  { route: '/admin/pricing/rates', title: 'Thread rates', description: 'Raw cost per unit for each thread.' },
  { route: '/admin/pricing/packages', title: 'Packages', description: 'Priced bundles of agent components.' },
  {
    route: '/admin/pricing/packages/new',
    title: 'New package',
    description: 'Details, components, then what stops a sale.',
  },
  {
    route: '/admin/pricing/packages/[id]',
    title: 'Package',
    description: 'Details, components and whether it can go on sale.',
  },
  { route: '/admin/pricing/policy', title: 'Pricing policy', description: 'Margin, grace, notice and cost guards.' },
  { route: '/admin/pricing/grants', title: 'Grants', description: 'Free allowances, and who may receive them.' },
  { route: '/admin/pricing/budgets', title: 'Budgets', description: 'Spend ceilings for each account class.' },
  {
    route: '/admin/pricing/coupons',
    title: 'Coupons',
    description: 'Discount codes, their limits and their packages.',
  },
  {
    route: '/admin/pricing/dashboard',
    title: 'Funding and margin',
    description: 'Spend against cost, and package margins.',
  },
  {
    route: '/admin/pricing/offerability',
    title: 'Offerability',
    description: 'Decide whether a relationship may be offered.',
  },
  { route: '/admin/operations', title: 'Operations', description: 'What needs attention across the platform.' },
  { route: '/admin/providers', title: 'Providers', description: 'The API keys WAOOAW uses, never shown back.' },
  {
    route: '/admin/agent-operation',
    title: 'Agent operation',
    description: 'Limits, connectors and where posts may go.',
  },
  {
    route: '/admin/professionals',
    title: 'Professionals',
    description: 'Decide which professionals customers can take on.',
  },
  {
    route: '/admin/azure-key-vault',
    title: 'Azure Key Vault',
    description: 'Add, see and show the secrets in the vault.',
  },
];

type Compiled = { segments: string[]; entry: PageRegistryEntry; fixed: number };

const compiled: Compiled[] = pageRegistry.map((entry) => {
  const segments = entry.route.split('/').filter(Boolean);
  return { segments, entry, fixed: segments.filter((segment) => !segment.startsWith('[')).length };
});

function segmentsOf(pathname: string): string[] {
  const path = pathname.split(/[?#]/)[0] ?? '';
  return path.split('/').filter(Boolean);
}

// The entry whose address has the same shape as the path, taking the one with the most fixed words when two fit.
export function pageMeta(pathname: string): PageMeta | null {
  const parts = segmentsOf(pathname);
  if (parts.length === 0) return null;
  let best: Compiled | null = null;
  for (const candidate of compiled) {
    if (candidate.segments.length !== parts.length) continue;
    const fits = candidate.segments.every((segment, index) => segment.startsWith('[') || segment === parts[index]);
    if (fits && (best === null || candidate.fixed > best.fixed)) best = candidate;
  }
  return best ? { title: best.entry.title, description: best.entry.description } : null;
}

export function documentTitleFor(pathname: string): string | null {
  const meta = pageMeta(pathname);
  return meta ? `${meta.title} | ${DOCUMENT_TITLE_SUFFIX}` : null;
}
