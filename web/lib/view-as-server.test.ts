/** @jest-environment node */

// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import { VIEW_AS_HEADER } from './view-as';
import { openView, readCustomers, sealView, viewAsFetch, viewCookieOptions } from './view-as-server';

jest.mock('next/headers', () => ({ cookies: jest.fn() }));

const base = 'http://localhost:5001';
const view = { ticket: 'ticket-1', label: 'Priya S. · p***@example.com', expiresAt: '2026-12-20T09:15:00Z' };
const before = Date.parse('2026-12-20T09:00:00Z');

describe('view as customer: the cookie', () => {
  beforeEach(() => {
    process.env.NEXTAUTH_SECRET = 'a-test-secret';
  });
  afterEach(() => {
    Reflect.deleteProperty(process.env, 'NEXTAUTH_SECRET');
  });

  it('is signed, so the ticket and the label are the ones the server sealed', () => {
    const sealed = sealView(view) as string;

    expect(openView(sealed, before)).toEqual(view);
    expect(sealed).not.toContain('ticket-1');
    const [body, signature] = sealed.split('.');
    const forged = Buffer.from(JSON.stringify({ ...view, label: 'Someone else' })).toString('base64url');
    expect(openView(`${forged}.${signature}`, before)).toBeNull();
    expect(openView(`${body}.AAAA`, before)).toBeNull();
    expect(openView(`${body}.${signature}.extra`, before)).toBeNull();
    expect(openView('garbage', before)).toBeNull();
    expect(openView(undefined, before)).toBeNull();
  });

  it('ends at the end time and cannot be made without a secret', () => {
    const sealed = sealView(view) as string;

    expect(openView(sealed, Date.parse('2026-12-20T09:15:00Z'))).toBeNull();
    Reflect.deleteProperty(process.env, 'NEXTAUTH_SECRET');
    expect(sealView(view)).toBeNull();
    expect(openView(sealed, before)).toBeNull();
  });

  it('is httpOnly and never lasts longer than fifteen minutes', () => {
    const options = viewCookieOptions(new Date(Date.now() + 3_600_000).toISOString());

    expect(options).toMatchObject({ httpOnly: true, sameSite: 'lax', path: '/' });
    expect(options.expires.getTime()).toBeLessThanOrEqual(Date.now() + 15 * 60 * 1000 + 1000);
  });
});

describe('view as customer: the call to the Business Platform', () => {
  const original = jest.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => new Response('{}'));
  const asFetch = original as unknown as typeof fetch;
  const viewing = viewAsFetch(asFetch, base, async () => ({ [VIEW_AS_HEADER]: 'ticket-1' }));
  const notViewing = viewAsFetch(asFetch, base, async () => ({}));
  const sent = () => new Headers(original.mock.calls.at(-1)?.[1]?.headers);

  beforeEach(() => original.mockClear());

  it('adds the ticket to a signed-in customer call, whatever its method, so a change is refused there', async () => {
    await viewing(`${base}/api/v1/employment/relationships`, { headers: { Authorization: 'Bearer tok' } });
    expect(sent().get(VIEW_AS_HEADER)).toBe('ticket-1');
    expect(sent().get('authorization')).toBe('Bearer tok');

    await viewing(`${base}/api/v1/identity/settings`, { method: 'PUT', headers: { Authorization: 'Bearer tok' } });
    expect(sent().get(VIEW_AS_HEADER)).toBe('ticket-1');
    expect(original.mock.calls.at(-1)?.[1]?.method).toBe('PUT');
  });

  it('leaves alone a call with no sign-in, a Founder route, another host, or no view', async () => {
    await viewing(`${base}/api/v1/professionals`, { cache: 'no-store' });
    expect(sent().has(VIEW_AS_HEADER)).toBe(false);

    await viewing(`${base}/api/v1/founder/view-as`, { headers: { Authorization: 'Bearer tok' } });
    expect(sent().has(VIEW_AS_HEADER)).toBe(false);

    await viewing('https://elsewhere.example/api/v1/employment', { headers: { Authorization: 'Bearer tok' } });
    expect(sent().has(VIEW_AS_HEADER)).toBe(false);

    await notViewing(`${base}/api/v1/employment/relationships`, { headers: { Authorization: 'Bearer tok' } });
    expect(sent().has(VIEW_AS_HEADER)).toBe(false);
    expect(original).toHaveBeenCalledTimes(4);
  });
});

describe('view as customer: the customer list', () => {
  it('keeps only what the picker shows and drops a row without a registration', () => {
    const read = readCustomers({
      items: [
        {
          registrationId: '7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11',
          displayName: 'Priya Sharma',
          maskedEmail: 'p***@example.com',
          status: 'REGISTERED',
          lastActiveAt: '2026-12-20T08:00:00Z',
          actorSubject: 'must-not-pass',
        },
        { displayName: 'No id' },
        'nonsense',
      ],
      nextCursor: 'next-1',
    });

    expect(read.nextCursor).toBe('next-1');
    expect(read.customers).toEqual([
      {
        registrationId: '7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11',
        displayName: 'Priya Sharma',
        maskedEmail: 'p***@example.com',
        maskedMobile: null,
        status: 'REGISTERED',
        lastActiveAt: '2026-12-20T08:00:00Z',
      },
    ]);
    expect(readCustomers(null)).toEqual({ customers: [], nextCursor: null });
  });
});
