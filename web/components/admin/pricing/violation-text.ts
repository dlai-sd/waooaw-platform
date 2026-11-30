// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R010
// Constitutional basis: C-023, C-049, C-059

import type { PricingViolation } from '@/lib/pricing-admin-client';

export type NamedViolation = { label: string; message: string; ratesLink: boolean };

const componentPath = /^components\[(\d+)\](?:\.recipe\[(\d+)\])?(?:\.([A-Za-z]+))?$/;

type Component = { componentId?: unknown; recipe?: unknown };

const fieldText: Record<string, string> = {
  componentId: 'name',
  kind: 'kind',
  cadence: 'cadence',
  selectableMaximum: 'selectable maximum',
  priceAllocationPaise: 'price share',
  recipe: 'recipe',
};

// A violation says where it is by list position (components[6]); the Founder reads names. The component and the
// recipe thread come from the body that was sent, and a thread that is not authorized points at the Rates screen.
export function nameViolation(violation: PricingViolation, body?: Record<string, unknown>): NamedViolation {
  const match = componentPath.exec(violation.path ?? '');
  const threadProblem = violation.code === 'RECIPE_THREAD_NOT_AUTHORIZED' || match?.[3] === 'threadId';
  if (!match) return { label: violation.path ?? '', message: violation.message, ratesLink: threadProblem };
  const components = Array.isArray(body?.components) ? (body.components as Component[]) : [];
  const component = components[Number(match[1])];
  const name =
    typeof component?.componentId === 'string' && component.componentId !== ''
      ? `component ${component.componentId}`
      : `component number ${Number(match[1]) + 1}`;
  const recipe = Array.isArray(component?.recipe) ? (component.recipe as Array<{ threadId?: unknown }>) : [];
  const thread = match[2] === undefined ? undefined : recipe[Number(match[2])]?.threadId;
  const field = match[3] && match[3] !== 'threadId' ? fieldText[match[3]] : undefined;
  const parts = [name];
  if (typeof thread === 'string') parts.push(`recipe thread ${thread}`);
  if (field) parts.push(field);
  return { label: parts.join(', '), message: violation.message, ratesLink: threadProblem };
}
