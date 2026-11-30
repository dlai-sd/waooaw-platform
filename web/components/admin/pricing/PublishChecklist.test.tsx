// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R010
// Constitutional basis: C-023, C-049, C-059

import { render, screen, within } from '@testing-library/react';
import { versionFixture } from '@/lib/pricing-admin-test-data';
import { PublishChecklist } from './PublishChecklist';
import { ILLUSTRATIVE_MARKER, isIllustrative, publishChecklist, recipeThreads } from './publish-checklist';
import { nameViolation } from './violation-text';

const component = (componentId: string, threadId: string) => ({
  componentId,
  kind: 'COUNTED',
  recipe: [{ threadId, unitsPerUnit: 1 }],
});

const body = {
  displayName: 'Starter',
  components: [
    component('CONTENT_PLAN', 'llm_mid_gemini'),
    component('PROACTIVE_MESSAGE', 'whatsapp_template_utility'),
  ],
};

const packageVersion = (state: string, overrides: Record<string, unknown> = {}) =>
  versionFixture({ kind: 'PACKAGE', state, body: { ...body, ...overrides } });

function steps(version = packageVersion('DRAFT'), threads: string[] = [], onSale: boolean | null = false) {
  return Object.fromEntries(publishChecklist(version, new Set(threads), onSale).map((step) => [step.id, step]));
}

test('a draft whose rate is not authorized says which thread and component, and leads to Rates', () => {
  const result = steps(packageVersion('DRAFT'), ['llm_mid_gemini']);

  expect(result.RATES).toMatchObject({ done: false, href: '/admin/pricing/rates', linkLabel: 'Open Rates' });
  expect(result.RATES.detail).toContain('whatsapp_template_utility (component PROACTIVE_MESSAGE)');
  expect(result.RATES.detail).not.toContain('llm_mid_gemini');
  expect(result.SIMULATED.done).toBe(false);
  expect(result.ON_SALE.done).toBe(false);
});

test('each state ticks exactly the steps it has passed, and on sale needs the sale fact', () => {
  const all = ['llm_mid_gemini', 'whatsapp_template_utility'];
  const done = (state: string, onSale: boolean | null = false) =>
    publishChecklist(packageVersion(state), new Set(all), onSale)
      .filter((step) => step.done)
      .map((step) => step.id);

  expect(done('DRAFT')).toEqual(['RATES']);
  expect(done('SIMULATED')).toEqual(['RATES', 'SIMULATED']);
  expect(done('SUBMITTED')).toEqual(['RATES', 'SIMULATED', 'SUBMITTED']);
  expect(done('AUTHORIZED')).toEqual(['RATES', 'SIMULATED', 'SUBMITTED', 'AUTHORIZED']);
  expect(done('EFFECTIVE', false)).toEqual(['RATES', 'SIMULATED', 'SUBMITTED', 'AUTHORIZED']);
  expect(done('EFFECTIVE', true)).toEqual(['RATES', 'SIMULATED', 'SUBMITTED', 'AUTHORIZED', 'ON_SALE']);
  expect(steps(packageVersion('EFFECTIVE'), all, false).ON_SALE.detail).toContain('Activate for sale');
  expect(steps(packageVersion('EFFECTIVE'), all, null).ON_SALE.detail).toContain('Only the Founder');
});

test('the seeded illustrative package cannot be submitted and the checklist explains it', () => {
  const illustrative = packageVersion('SIMULATED', { displayName: `Starter ${ILLUSTRATIVE_MARKER}` });

  expect(isIllustrative(illustrative)).toBe(true);
  expect(isIllustrative(packageVersion('SIMULATED'))).toBe(false);
  const result = steps(illustrative, ['llm_mid_gemini', 'whatsapp_template_utility']);
  expect(result.REAL_PACKAGE).toMatchObject({ done: false, linkLabel: 'New version from this' });
  expect(result.REAL_PACKAGE.href).toBe(`/admin/pricing/packages/new?from=${illustrative.versionId}`);
});

test('the checklist shows Done and Missing with a link only where something is missing', () => {
  render(
    <PublishChecklist authorizedThreadIds={['llm_mid_gemini']} onSale={false} version={packageVersion('SIMULATED')} />
  );

  const list = within(screen.getByRole('region', { name: 'Publish checklist' }));
  expect(list.getByText(/Rate threads authorized/).closest('li')).toHaveTextContent('Missing');
  expect(list.getByRole('link', { name: 'Open Rates' })).toHaveAttribute('href', '/admin/pricing/rates');
  expect(list.getByText(/Package simulated/).closest('li')).toHaveTextContent('Done');
  expect(
    list
      .getByText(/Package simulated/)
      .closest('li')
      ?.querySelector('a')
  ).toBeNull();
  expect(list.getAllByRole('link', { name: 'Open Review and sale' })).toHaveLength(3);
});

test('recipeThreads reads every thread with its component', () => {
  expect(recipeThreads(body)).toEqual([
    { componentId: 'CONTENT_PLAN', threadId: 'llm_mid_gemini' },
    { componentId: 'PROACTIVE_MESSAGE', threadId: 'whatsapp_template_utility' },
  ]);
  expect(recipeThreads({})).toEqual([]);
});

test('a violation names the component and the thread, never a list position, and a thread leads to Rates', () => {
  const sent = { components: [component('A', 'x'), component('B', 'y'), component('AD_BOOST', 'ad_spend_meta')] };

  const thread = nameViolation(
    {
      code: 'RECIPE_THREAD_NOT_AUTHORIZED',
      path: 'components[2].recipe[0].threadId',
      message: 'Thread ad_spend_meta has no active Founder-authorized catalogue entry',
    },
    sent
  );
  expect(thread).toEqual({
    label: 'component AD_BOOST, recipe thread ad_spend_meta',
    message: 'Thread ad_spend_meta has no active Founder-authorized catalogue entry',
    ratesLink: true,
  });
  expect(thread.label).not.toContain('[');

  const cadence = nameViolation(
    { code: 'PACKAGE_CADENCE', path: 'components[1].cadence', message: 'Bad cadence' },
    sent
  );
  expect(cadence).toMatchObject({ label: 'component B, cadence', ratesLink: false });
  const unknown = nameViolation({ code: 'X', path: 'components[7].kind', message: 'm' }, sent);
  expect(unknown.label).toBe('component number 8, kind');
  const price = nameViolation({ code: 'PRICING_BELOW_FLOOR', path: 'priceInclGstPaise', message: 'Too low' }, sent);
  expect(price).toEqual({ label: 'priceInclGstPaise', message: 'Too low', ratesLink: false });
});
