// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R010
// Constitutional basis: C-023, C-049, C-059

import type { PricingVersion } from '@/lib/pricing-admin-client';

// The seeded example package carries this in its display name; the billing owner refuses to submit it too.
export const ILLUSTRATIVE_MARKER = 'ILLUSTRATIVE_NOT_FOR_SALE';

export type ChecklistStep = {
  id: 'REAL_PACKAGE' | 'RATES' | 'SIMULATED' | 'SUBMITTED' | 'AUTHORIZED' | 'ON_SALE';
  label: string;
  done: boolean;
  detail: string;
  href: string;
  linkLabel: string;
};

export function isIllustrative(version: Pick<PricingVersion, 'body'>): boolean {
  return typeof version.body.displayName === 'string' && version.body.displayName.includes(ILLUSTRATIVE_MARKER);
}

type Recipe = { componentId?: unknown; recipe?: unknown };

// Each component with the rate threads its recipe uses, so a missing rate can be named by its component.
export function recipeThreads(body: Record<string, unknown>): Array<{ componentId: string; threadId: string }> {
  const components = Array.isArray(body.components) ? (body.components as Recipe[]) : [];
  return components.flatMap((component) =>
    (Array.isArray(component.recipe) ? (component.recipe as Array<{ threadId?: unknown }>) : []).flatMap((entry) =>
      typeof entry.threadId === 'string'
        ? [
            {
              componentId: typeof component.componentId === 'string' ? component.componentId : 'a component',
              threadId: entry.threadId,
            },
          ]
        : []
    )
  );
}

const past = (state: string, ...states: string[]) => states.includes(state);

// What stands between a package draft and a customer being able to hire it, each step done or missing and the screen
// that does it. `onSale` is null when the reader may not see it (only the Founder can).
export function publishChecklist(
  version: PricingVersion,
  authorizedThreadIds: ReadonlySet<string>,
  onSale: boolean | null
): ChecklistStep[] {
  const here = `/admin/pricing/packages/${version.versionId}?tab=review`;
  const missing = recipeThreads(version.body).filter((entry) => !authorizedThreadIds.has(entry.threadId));
  const steps: ChecklistStep[] = [];
  if (isIllustrative(version)) {
    steps.push({
      id: 'REAL_PACKAGE',
      label: 'A real package, not the illustrative example',
      done: false,
      detail: `Its display name carries ${ILLUSTRATIVE_MARKER}, so it cannot be submitted. Start a new version from it with a real display name.`,
      href: `/admin/pricing/packages/new?from=${version.versionId}`,
      linkLabel: 'New version from this',
    });
  }
  steps.push(
    {
      id: 'RATES',
      label: 'Rate threads authorized',
      done: missing.length === 0,
      detail:
        missing.length === 0
          ? 'Every thread its components use has a rate in force.'
          : `No rate in force for ${[...new Set(missing.map((entry) => `${entry.threadId} (component ${entry.componentId})`))].join(', ')}.`,
      href: '/admin/pricing/rates',
      linkLabel: 'Open Rates',
    },
    {
      id: 'SIMULATED',
      label: 'Package simulated',
      done: past(version.state, 'SIMULATED', 'SUBMITTED', 'AUTHORIZED', 'EFFECTIVE'),
      detail: 'The simulation checks the floor and the margin.',
      href: here,
      linkLabel: 'Open Review and sale',
    },
    {
      id: 'SUBMITTED',
      label: 'Submitted',
      done: past(version.state, 'SUBMITTED', 'AUTHORIZED', 'EFFECTIVE'),
      detail: 'Submitted to the Founder after the simulation.',
      href: here,
      linkLabel: 'Open Review and sale',
    },
    {
      id: 'AUTHORIZED',
      label: 'Authorized',
      done: past(version.state, 'AUTHORIZED', 'EFFECTIVE'),
      detail: 'Only the Founder authorizes, with a fresh sign-in.',
      href: here,
      linkLabel: 'Open Review and sale',
    },
    {
      id: 'ON_SALE',
      label: 'Put on sale',
      done: onSale === true,
      detail:
        onSale === true
          ? 'New customers can hire it.'
          : version.state !== 'EFFECTIVE'
            ? 'Possible once it is authorized and in force.'
            : onSale === null
              ? 'In force. Only the Founder can put it on sale.'
              : 'In force but not on sale yet: press Activate for sale.',
      href: here,
      linkLabel: 'Open Review and sale',
    }
  );
  return steps;
}
