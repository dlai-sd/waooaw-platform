/** @jest-environment node */

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004
// Constitutional basis: C-023, C-059, C-063

import { overview } from '@/components/billing/billing-test-data';
import { getBillingOverview } from './billing';

const originalFetch = global.fetch;

describe('getBillingOverview', () => {
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it("reads the signed-in customer's billing from the Business Platform with their own token", async () => {
    global.fetch = jest.fn().mockResolvedValue({ ok: true, status: 200, json: async () => overview() });

    const result = await getBillingOverview('customer-token');

    expect(result).toEqual({ kind: 'ok', overview: overview() });
    const [url, init] = jest.mocked(global.fetch).mock.calls[0];
    expect(url).toBe('http://localhost:5001/api/v1/customer/billing');
    expect((init as RequestInit).headers).toMatchObject({ Authorization: 'Bearer customer-token' });
  });

  it.each([
    ['the owner refuses', { ok: false, status: 503, json: async () => ({}) }],
    ['the answer is not a billing overview', { ok: true, status: 200, json: async () => ({ hires: 'none' }) }],
  ])('is unavailable, never an empty page, when %s', async (_name, response) => {
    global.fetch = jest.fn().mockResolvedValue(response);
    expect(await getBillingOverview('customer-token')).toEqual({ kind: 'unavailable' });
  });

  it('asks an unregistered customer (403) to finish registration instead of reporting an outage', async () => {
    global.fetch = jest.fn().mockResolvedValue({ ok: false, status: 403, json: async () => ({}) });
    expect(await getBillingOverview('customer-token')).toEqual({ kind: 'registration-required' });
  });

  it('is unavailable when the Business Platform cannot be reached', async () => {
    global.fetch = jest.fn().mockRejectedValue(new Error('connect ECONNREFUSED'));
    expect(await getBillingOverview('customer-token')).toEqual({ kind: 'unavailable' });
  });
});
