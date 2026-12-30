// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S13 (WC232 WP1)
// Constitutional basis: C-001, C-023, C-059

import type { Availability } from './availability';

// The direct rights, reachable without inference. Each names its existing route and is reached by a plain link or the
// existing stop control: none needs a model, none adds a strong-auth step, and none is a consent-withdraw control (no
// owner route exists). `defaultAvailability` is what the experience may claim before the server says more.
export type RightId = 'STOP' | 'DELEGATED_AUTONOMY' | 'BILLING' | 'DATA_REQUESTS' | 'EVIDENCE_EXPORT' | 'LEARNING';

export type Right = {
  id: RightId;
  labelKey: string;
  // Where the customer goes (plain link); null for the stop, which is the existing stop control.
  href: (relationshipId: string) => string | null;
  // The existing web route the destination calls.
  route: (relationshipId: string) => string;
  needsModel: false;
  // The server flag that gates it, when one exists; availability is then unknown until the server says.
  flag?: string;
  defaultAvailability: Availability;
};

const enc = encodeURIComponent;

export const RIGHTS: readonly Right[] = [
  {
    id: 'STOP',
    labelKey: 'rightStop',
    href: () => null,
    route: () => '/api/emergency-stop',
    needsModel: false,
    defaultAvailability: 'AVAILABLE',
  },
  {
    id: 'DELEGATED_AUTONOMY',
    labelKey: 'rightDelegatedAutonomy',
    href: (id) => `/relationships/${enc(id)}`,
    route: (id) => `/api/relationships/${enc(id)}/delegated-autonomy`,
    needsModel: false,
    defaultAvailability: 'AVAILABLE',
  },
  {
    id: 'BILLING',
    labelKey: 'rightBilling',
    href: () => '/billing',
    route: () => '/api/billing',
    needsModel: false,
    defaultAvailability: 'AVAILABLE',
  },
  {
    id: 'DATA_REQUESTS',
    labelKey: 'rightDataRequests',
    href: () => '/settings',
    route: () => '/api/customer-data-requests',
    needsModel: false,
    defaultAvailability: 'AVAILABLE',
  },
  {
    id: 'EVIDENCE_EXPORT',
    labelKey: 'rightEvidenceExport',
    href: () => '/billing',
    route: (id) => `/api/relationships/${enc(id)}/evidence-export`,
    needsModel: false,
    defaultAvailability: 'AVAILABLE',
  },
  {
    id: 'LEARNING',
    labelKey: 'rightLearning',
    href: (id) => `/relationships/${enc(id)}/corrections`,
    // Export and selective lesson erasure exist only on the flagged owner route; the web reads corrections today.
    route: (id) => `/api/relationships/${enc(id)}/learning-corrections`,
    needsModel: false,
    flag: 'Ledger:OwnerEvidence:Enabled',
    defaultAvailability: 'UNKNOWN_INTERIM',
  },
];

// A stopped or forbidden relationship still shows every right; only the stop itself becomes "already stopped".
export function rightsFor(relationshipId: string, options: { stopped?: boolean } = {}) {
  return RIGHTS.map((right) => ({
    ...right,
    availability: (right.id === 'STOP' && options.stopped ? 'STOPPED' : right.defaultAvailability) as Availability,
    href: right.href(relationshipId),
    route: right.route(relationshipId),
  }));
}
