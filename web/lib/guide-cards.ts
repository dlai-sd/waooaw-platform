// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R006
// Implements: architecture/reference/ux/customer-portal-layout-choices-amendment.md M4
// Constitutional basis: C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)

// The guide is written text chosen by the route. It makes no request, calls no model and shows no figure, so everything it
// says is true of the screen whoever reads it.
export const guideCardKeys = [
  'guideAgents',
  'guideMarketplace',
  'guideAlerts',
  'guideSettings',
  'guideConversation',
  'guidePricing',
] as const;
export type GuideCardKey = (typeof guideCardKeys)[number];

const routes: ReadonlyArray<readonly [prefix: string, key: GuideCardKey]> = [
  ['/professionals/mine', 'guideAgents'],
  ['/marketplace', 'guideMarketplace'],
  ['/alerts', 'guideAlerts'],
  ['/settings', 'guideSettings'],
  ['/relationships', 'guideConversation'],
  ['/admin/pricing', 'guidePricing'],
];

export function guideCardFor(pathname: string): GuideCardKey | undefined {
  return routes.find(([prefix]) => pathname === prefix || pathname.startsWith(`${prefix}/`))?.[1];
}
