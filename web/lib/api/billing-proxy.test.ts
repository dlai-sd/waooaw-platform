/** @jest-environment node */

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R006, WC186-R008
// Constitutional basis: C-023, C-026, C-059, C-063

import { NextRequest } from 'next/server';
import { getCustomerProfile } from '@/lib/api/identity';
import { billingRoute, proxyBilling } from './billing-proxy';

jest.mock('@/lib/api/identity', () => ({ getCustomerProfile: jest.fn() }));

const originalFetch = global.fetch;
const relationship = '11111111-1111-4111-8111-111111111111';
const document = '22222222-2222-4222-8222-222222222222';
const key = '33333333-3333-4333-8333-333333333333';

function call(method: string, path: string, body?: unknown, headers: Record<string, string> = {}) {
  const request = new NextRequest(`http://localhost/api/billing/${path}`, {
    method,
    headers: { 'content-type': 'application/json', ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return proxyBilling(request, 'customer-token', path.split('/'));
}

describe('billing proxy', () => {
  afterEach(() => {
    global.fetch = originalFetch;
    jest.restoreAllMocks();
  });

  it('forwards only the listed billing calls', () => {
    expect(billingRoute('GET', ['overview'])).toEqual({ path: '', idempotent: false });
    expect(billingRoute('POST', ['relationships', relationship, 'changes'])).toEqual({
      path: `/relationships/${relationship}/changes`,
      idempotent: true,
    });
    expect(billingRoute('POST', ['relationships', relationship, 'consequence'])?.idempotent).toBe(false);
    expect(billingRoute('GET', ['relationships', relationship, 'evidence-exports', document])).toEqual({
      path: `/relationships/${relationship}/evidence-exports/${document}`,
      idempotent: false,
    });
    for (const [method, path] of [
      ['DELETE', ['overview']],
      ['GET', ['relationships', relationship, 'changes']],
      ['POST', ['relationships', 'not-a-uuid', 'changes']],
      ['GET', ['documents', `${document}/../../admin`]],
      ['GET', ['admin', 'money']],
    ] as const)
      expect(billingRoute(method, path)).toBeUndefined();
  });

  it('refuses a call outside the list without reaching the Business Platform', async () => {
    global.fetch = jest.fn();
    const response = await call('GET', 'admin/money');
    expect(response.status).toBe(404);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('sends the customer token and a correlation id to the Business Platform and nothing the browser chose about the tenant', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue(new Response(JSON.stringify({ schemaVersion: '1.0', hires: [] }), { status: 200 }));
    const response = await call('GET', 'overview', undefined, { 'x-tenant-id': 'someone-else' });

    expect(response.status).toBe(200);
    expect(response.headers.get('cache-control')).toBe('no-store');
    const [url, init] = jest.mocked(global.fetch).mock.calls[0];
    expect(url).toBe('http://localhost:5001/api/v1/customer/billing');
    const headers = (init as RequestInit).headers as Record<string, string>;
    expect(headers.Authorization).toBe('Bearer customer-token');
    expect(headers['X-Correlation-ID']).toMatch(/^[0-9a-f-]{36}$/);
    expect(headers['x-tenant-id']).toBeUndefined();
  });

  it('needs a request key for a change, so a double click is one change, and forwards it unchanged', async () => {
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({ status: 'PENDING' }), { status: 200 }));
    const missing = await call('POST', `relationships/${relationship}/changes`, {
      kind: 'TERMINATE',
      acknowledged: true,
    });
    expect(missing.status).toBe(400);
    expect(global.fetch).not.toHaveBeenCalled();

    const sent = await call(
      'POST',
      `relationships/${relationship}/changes`,
      { kind: 'TERMINATE', acknowledged: true },
      { 'idempotency-key': key }
    );
    expect(sent.status).toBe(200);
    const [url, init] = jest.mocked(global.fetch).mock.calls[0];
    expect(url).toBe(`http://localhost:5001/api/v1/customer/billing/relationships/${relationship}/changes`);
    expect((init as RequestInit).headers).toMatchObject({ 'Idempotency-Key': key });
    expect(JSON.parse(String((init as RequestInit).body))).toEqual({ kind: 'TERMINATE', acknowledged: true });
  });

  it('passes a refusal from the Business Platform through with its status', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue(
        new Response(
          JSON.stringify({ code: 'ONLY_THE_ACCOUNT_OWNER', detail: 'Only the account owner can change this.' }),
          { status: 403 }
        )
      );
    const response = await call('POST', `relationships/${relationship}/consequence`, { kind: 'TERMINATE' });
    expect(response.status).toBe(403);
    expect(await response.json()).toMatchObject({ code: 'ONLY_THE_ACCOUNT_OWNER' });
  });

  it('says billing is unavailable, and that nothing changed, when the Business Platform does not answer', async () => {
    global.fetch = jest.fn().mockRejectedValue(new Error('connect ECONNREFUSED'));
    const response = await call('GET', 'overview');
    expect(response.status).toBe(503);
    expect(await response.json()).toMatchObject({ code: 'BILLING_UNAVAILABLE' });

    global.fetch = jest.fn().mockResolvedValue(new Response('<html>bad gateway</html>', { status: 502 }));
    expect((await call('GET', 'overview')).status).toBe(503);
  });

  it('refuses an oversized request body', async () => {
    global.fetch = jest.fn();
    const response = await call('POST', `relationships/${relationship}/consequence`, {
      kind: 'PAUSE',
      padding: 'x'.repeat(20000),
    });
    expect(response.status).toBe(400);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('serves a tax document inline, so it opens in the browser, prints cleanly and can run nothing', async () => {
    global.fetch = jest.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          documentNumber: 'WAOOAW/2026-27/000042',
          documentKind: 'TAX_INVOICE',
          contentType: 'text/html; charset=utf-8',
          body: '<article><h1>Tax Invoice WAOOAW/2026-27/000042</h1></article>',
        }),
        { status: 200 }
      )
    );
    const response = await call('GET', `documents/${document}`);

    expect(response.status).toBe(200);
    expect(response.headers.get('content-disposition')).toBe('inline; filename="WAOOAW-2026-27-000042.html"');
    expect(response.headers.get('content-security-policy')).toBe("default-src 'none'; style-src 'unsafe-inline'");
    expect(response.headers.get('x-content-type-options')).toBe('nosniff');
    const html = await response.text();
    expect(html).toContain('<article><h1>Tax Invoice WAOOAW/2026-27/000042</h1></article>');
    expect(html).toContain('<title>WAOOAW/2026-27/000042</title>');
    expect(html).toContain('@media print');
    expect(html).toContain('@page{size:A4');
  });

  it('reads and writes the billing profile through the Business Platform and offers the registered name until one is saved', async () => {
    jest.mocked(getCustomerProfile).mockResolvedValue({
      displayName: 'Asha Rao',
      organizationDisplayName: ' Asha Studio ',
    } as never);
    global.fetch = jest.fn().mockResolvedValue(new Response(JSON.stringify({ schemaVersion: '1.0', profile: null })));
    const empty = await call('GET', 'profile');
    expect(await empty.json()).toEqual({ schemaVersion: '1.0', profile: null, suggestedName: 'Asha Studio' });
    expect(jest.mocked(global.fetch).mock.calls[0][0]).toBe('http://localhost:5001/api/v1/customer/billing/profile');

    const stored = { legalName: 'Asha Studio', gstin: null, address: null, stateCode: '29' };
    global.fetch = jest
      .fn()
      .mockImplementation(async () => new Response(JSON.stringify({ schemaVersion: '1.0', profile: stored })));
    const saved = await call('PUT', 'profile', { legalName: 'Asha Studio', stateCode: '29' });
    expect(saved.status).toBe(200);
    const [url, init] = jest.mocked(global.fetch).mock.calls[0];
    expect(url).toBe('http://localhost:5001/api/v1/customer/billing/profile');
    expect((init as RequestInit).method).toBe('PUT');
    expect(JSON.parse(String((init as RequestInit).body))).toEqual({ legalName: 'Asha Studio', stateCode: '29' });

    const read = await call('GET', 'profile');
    expect(await read.json()).toEqual({ schemaVersion: '1.0', profile: stored });
    expect(billingRoute('PUT', ['profile'])).toEqual({ path: '/profile', idempotent: false });
    expect(billingRoute('POST', ['profile'])).toBeUndefined();
  });

  it('answers another customer’s document as not found, as the Business Platform does', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue(new Response(JSON.stringify({ code: 'DOCUMENT_NOT_FOUND' }), { status: 404 }));
    const response = await call('GET', `documents/${document}`);
    expect(response.status).toBe(404);
    expect(response.headers.get('content-disposition')).toBeNull();
  });
});
