// Implements: work-contracts/WC-078-public-acquisition-experience-plan.md §Configurable Public Experience Contract
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md P-07 (one trial length for every public text)
// Constitutional basis: C-002 (Evidence Integrity), C-059 (Implementation Traceability), C-049 (Honest Limitation)

// The free trial lasts this many days, the same as the agent trial policy and the trial card. Every public text takes its number from here.
export const TRIAL_DAYS = 14;

export const siteConfig = {
  name: 'WAOOAW',
  company: 'DLAI Satellite Data (OPC) Pvt Ltd',
  canonicalOrigin: process.env.NEXTAUTH_URL ?? process.env.NEXT_PUBLIC_CANONICAL_ORIGIN ?? 'https://waooaw.com',
  contactEmail: 'customersupport@dlaisd.com',
  environment: process.env.NEXT_PUBLIC_WAOOAW_ENVIRONMENT ?? 'demo',
  locales: ['en', 'hi', 'mr', 'ta', 'te', 'kn', 'gu', 'bn', 'ml', 'pa', 'ur'],
  announcement: {
    enabled: true,
    headline: `Try WAOOAW AI Agents free for ${TRIAL_DAYS} days`,
    detail: 'no card required, no commitment.',
    ctaLabel: 'Start your free trial',
    href: '/register',
    revision: 'free-trial-2026-09',
  },
  legalIdentity: {
    copyrightYear: 2026,
    cin: 'U62090PN2024OPC230499',
    registeredLocality: 'Viman Nagar, Pune 411014',
    registeredAddress: 'C8, Everest Heights, Park Road, Viman Nagar, Pune 411014, Maharashtra, India',
    grievanceOfficer: 'Yogesh Khandge',
  },
  sectionSwitches: {
    professionalPreview: true,
    trustJourney: true,
    finalAction: true,
    platformDna: true,
  },
  socialLinks: [],
  publicNavigation: [
    { href: '/', label: 'Home' },
    { href: '/professionals', label: 'Professionals' },
    { href: '/blogs', label: 'Blog' },
    { href: '/about', label: 'About' },
  ],
  footerGroups: [
    {
      label: 'Platform',
      links: [
        { href: '/professionals', label: 'Professionals' },
        { href: '/blogs', label: 'Blog' },
        { href: '/constitution', label: 'Constitution' },
      ],
    },
    {
      label: 'Company',
      links: [
        { href: '/about', label: 'About' },
        { href: '/careers', label: 'Careers' },
        { href: '/press', label: 'Press' },
        { href: '/contact', label: 'Contact' },
      ],
    },
    {
      label: 'Legal',
      links: [
        { href: '/privacy', label: 'Privacy' },
        { href: '/data-deletion', label: 'Data deletion' },
        { href: '/terms', label: 'Terms' },
        { href: '/cookies', label: 'Cookies' },
        { href: '/refund', label: 'Refunds' },
        { href: '/grievance', label: 'Grievance' },
      ],
    },
  ],
} as const;

export function absoluteUrl(path: string): string {
  return new URL(path, siteConfig.canonicalOrigin).toString();
}
