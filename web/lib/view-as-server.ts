import 'server-only';

// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import { createHmac, timingSafeEqual } from 'node:crypto';
import { cookies } from 'next/headers';
import { logServerFailure, readServerResponse } from '@/lib/server-failure';
import {
  VIEW_AS_COOKIE,
  VIEW_AS_HEADER,
  VIEW_AS_MAX_AGE_SECONDS,
  type ViewAsState,
  cleanViewAsLabel,
  notViewing,
  viewAsApplies,
} from '@/lib/view-as';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';
const noStore = { Accept: 'application/json', 'Cache-Control': 'no-store' } as const;

// What the Founder's browser holds while viewing: the Business Platform's own signed ticket (it names the Founder and ends in
// 15 minutes there too), the label the banner shows, and the end time. The cookie is httpOnly and signed, so a person can
// neither read the ticket nor change the label or the time.
export type ViewCookie = { ticket: string; label: string; expiresAt: string };

const signingKey = () => (process.env.NEXTAUTH_SECRET ? `${process.env.NEXTAUTH_SECRET}:founder-view-as` : null);

function sign(body: string, key: string): Buffer {
  return createHmac('sha256', key).update(body).digest();
}

export function sealView(view: ViewCookie): string | null {
  const key = signingKey();
  if (!key) return null;
  const body = Buffer.from(JSON.stringify(view)).toString('base64url');
  return `${body}.${sign(body, key).toString('base64url')}`;
}

export function openView(value: string | undefined, now: number = Date.now()): ViewCookie | null {
  const key = signingKey();
  if (!key || !value) return null;
  const parts = value.split('.');
  if (parts.length !== 2 || !parts[0] || !parts[1]) return null;
  const given = Buffer.from(parts[1], 'base64url');
  const expected = sign(parts[0], key);
  if (given.length !== expected.length || !timingSafeEqual(given, expected)) return null;
  try {
    const view = JSON.parse(Buffer.from(parts[0], 'base64url').toString('utf8')) as Partial<ViewCookie>;
    if (typeof view.ticket !== 'string' || typeof view.label !== 'string' || typeof view.expiresAt !== 'string') {
      return null;
    }
    const ends = Date.parse(view.expiresAt);
    if (Number.isNaN(ends) || ends <= now) return null;
    return { ticket: view.ticket, label: cleanViewAsLabel(view.label), expiresAt: view.expiresAt };
  } catch (error) {
    // A signed cookie with unreadable content is not a view; the page shows no banner.
    logServerFailure('web.view_as.cookie_unreadable', error);
    return null;
  }
}

export function viewCookieOptions(expiresAt: string) {
  const ends = Date.parse(expiresAt);
  const latest = Date.now() + VIEW_AS_MAX_AGE_SECONDS * 1000;
  return {
    httpOnly: true,
    sameSite: 'lax' as const,
    secure: process.env.NODE_ENV === 'production',
    path: '/',
    expires: new Date(Number.isNaN(ends) ? latest : Math.min(ends, latest)),
  };
}

// The view this request is under, or null. It reads nothing but the cookie; outside a request it is null.
export async function currentView(): Promise<ViewCookie | null> {
  try {
    return openView((await cookies()).get(VIEW_AS_COOKIE)?.value);
  } catch (error) {
    // Outside a request there are no cookies to read; that is not a view.
    logServerFailure('web.view_as.cookies_unavailable', error);
    return null;
  }
}

export async function viewAsState(): Promise<ViewAsState> {
  const view = await currentView();
  return view ? { viewing: true, label: view.label, expiresAt: view.expiresAt } : notViewing;
}

export async function viewAsHeaders(): Promise<Record<string, string>> {
  const view = await currentView();
  return view ? { [VIEW_AS_HEADER]: view.ticket } : {};
}

// Adds the view header to a signed-in customer call to the Business Platform while a view is on. Whatever the method: the Business
// Platform refuses anything but a read while it carries the header, so a change can never reach the viewed customer.
export function viewAsFetch(
  original: typeof fetch,
  baseUrl: string = businessPlatformUrl,
  read: () => Promise<Record<string, string>> = viewAsHeaders
): typeof fetch {
  const wrapped = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = input instanceof Request ? input.url : input.toString();
    if (!viewAsApplies(url, baseUrl)) return original(input, init);
    const headers = new Headers(input instanceof Request ? input.headers : undefined);
    new Headers(init?.headers).forEach((value, name) => headers.set(name, value));
    if (!headers.has('authorization')) return original(input, init);
    const extra = await read();
    const entries = Object.entries(extra);
    if (entries.length === 0) return original(input, init);
    for (const [name, value] of entries) headers.set(name, value);
    return original(input, { ...init, headers });
  }) as typeof fetch;
  // Keep what the framework marks on its own fetch, so it does not wrap this one again.
  return Object.assign(wrapped, original);
}

const installed = Symbol.for('waooaw.founder-view-as-fetch');

// Once per server process. Every Business Platform call made for a customer page then carries the view while one is on.
export function installViewAsFetch(): void {
  const scope = globalThis as typeof globalThis & { [installed]?: boolean };
  if (scope[installed] || process.env.NODE_ENV === 'test') return;
  scope[installed] = true;
  globalThis.fetch = viewAsFetch(globalThis.fetch);
}

export type StartViewResult =
  | { ok: true; ticket: string; expiresAt: string }
  | { ok: false; status: number; code: string };

export async function startView(accessToken: string, registrationId: string): Promise<StartViewResult> {
  try {
    const response = await fetch(`${businessPlatformUrl}/api/v1/founder/view-as`, {
      method: 'POST',
      headers: { ...noStore, Authorization: `Bearer ${accessToken}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ registrationId }),
      cache: 'no-store',
    });
    const payload = (await readServerResponse(response, 'web.founder.view_as.response_invalid', {})) as {
      ticket?: unknown;
      expiresAt?: unknown;
      code?: unknown;
    };
    if (response.ok && typeof payload.ticket === 'string' && typeof payload.expiresAt === 'string') {
      return { ok: true, ticket: payload.ticket, expiresAt: payload.expiresAt };
    }
    return {
      ok: false,
      status: response.ok ? 502 : response.status,
      code: typeof payload.code === 'string' ? payload.code : 'FOUNDER_VIEW_AS_UNAVAILABLE',
    };
  } catch (error) {
    logServerFailure('web.founder.view_as.start_failed', error);
    return { ok: false, status: 503, code: 'FOUNDER_VIEW_AS_UNAVAILABLE' };
  }
}

// Best effort: the view also ends by itself, and the cookie is cleared whatever this answers.
export async function endView(accessToken: string, ticket: string): Promise<void> {
  try {
    await fetch(`${businessPlatformUrl}/api/v1/founder/view-as`, {
      method: 'DELETE',
      headers: { ...noStore, Authorization: `Bearer ${accessToken}`, [VIEW_AS_HEADER]: ticket },
      cache: 'no-store',
    });
  } catch (error) {
    logServerFailure('web.founder.view_as.end_failed', error);
  }
}

export type ViewableCustomer = {
  registrationId: string;
  displayName: string | null;
  maskedEmail: string | null;
  maskedMobile: string | null;
  status: string;
  lastActiveAt: string | null;
};

export type ViewAsPickerState =
  | { kind: 'ready'; switchOn: boolean; customers: ViewableCustomer[]; nextCursor: string | null }
  | { kind: 'unavailable' };

const text = (value: unknown): string | null => (typeof value === 'string' && value.length > 0 ? value : null);

export function readCustomers(payload: unknown): { customers: ViewableCustomer[]; nextCursor: string | null } {
  const record = typeof payload === 'object' && payload !== null ? (payload as Record<string, unknown>) : {};
  const items = Array.isArray(record.items) ? record.items : [];
  const customers = items.flatMap((item): ViewableCustomer[] => {
    if (typeof item !== 'object' || item === null) return [];
    const row = item as Record<string, unknown>;
    const registrationId = text(row.registrationId);
    return registrationId
      ? [
          {
            registrationId,
            displayName: text(row.displayName),
            maskedEmail: text(row.maskedEmail),
            maskedMobile: text(row.maskedMobile),
            status: text(row.status) ?? '',
            lastActiveAt: text(row.lastActiveAt),
          },
        ]
      : [];
  });
  return { customers, nextCursor: text(record.nextCursor) };
}

// The Founder page's read: whether the switch is on and, when it is, the latest customers with masked contact details only.
export async function loadViewAsPicker(
  accessToken: string,
  filters: { name?: string; cursor?: string } = {}
): Promise<ViewAsPickerState> {
  const headers = { ...noStore, Authorization: `Bearer ${accessToken}` };
  try {
    const status = await fetch(`${businessPlatformUrl}/api/v1/founder/view-as`, { headers, cache: 'no-store' });
    if (!status.ok) return { kind: 'unavailable' };
    const state = (await readServerResponse(status, 'web.founder.view_as.status_invalid', {})) as {
      switchOn?: unknown;
    };
    if (state.switchOn !== true) return { kind: 'ready', switchOn: false, customers: [], nextCursor: null };
    const query = new URLSearchParams({ pageSize: '10', status: 'REGISTERED' });
    if (filters.name?.trim()) query.set('name', filters.name.trim().slice(0, 120));
    if (filters.cursor) query.set('cursor', filters.cursor);
    const list = await fetch(`${businessPlatformUrl}/api/v1/operations/customers?${query.toString()}`, {
      headers,
      cache: 'no-store',
    });
    if (!list.ok) return { kind: 'unavailable' };
    return {
      kind: 'ready',
      switchOn: true,
      ...readCustomers(await readServerResponse(list, 'web.founder.view_as.customers_invalid', {})),
    };
  } catch (error) {
    logServerFailure('web.founder.view_as.picker_failed', error);
    return { kind: 'unavailable' };
  }
}
