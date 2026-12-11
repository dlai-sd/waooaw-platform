/** @jest-environment node */

// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches screen, package G)
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

import { groupSwitches, parseSwitchList, problemFrom } from '@/lib/founder-switches';
import { founderSwitchRouteAllowed } from '@/lib/founder-switches-server';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { NextRequest } from 'next/server';

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));

const context = (path?: string[]) => ({ params: Promise.resolve({ path }) });
const origin = 'http://localhost';

function write(method: 'PUT' | 'DELETE', path: string, body?: string, headers: Record<string, string> = {}) {
  return new NextRequest(`${origin}/api/platform/switches/${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', Origin: origin, ...headers },
    body,
  });
}

describe('founder switches proxy', () => {
  const originalFetch = global.fetch;
  beforeEach(() => {
    jest.clearAllMocks();
    jest.mocked(accessTokenFromRequest).mockResolvedValue('tok');
  });
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('wc219_fs_ui_18 requires a secure session and refuses a cross-origin write before anything is sent', async () => {
    global.fetch = jest.fn();
    const { GET, PUT } = await import('@/app/api/platform/switches/[[...path]]/route');
    jest.mocked(accessTokenFromRequest).mockResolvedValueOnce(undefined);

    expect((await GET(new NextRequest(`${origin}/api/platform/switches`), context())).status).toBe(401);
    const crossSite = write('PUT', 'a_key', '{}', { Origin: 'https://evil.example', 'Sec-Fetch-Site': 'cross-site' });
    expect((await PUT(crossSite, context(['a_key']))).status).toBe(403);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('wc219_fs_ui_19 forwards the list and one change to the Founder routes with the bearer, and nothing else', async () => {
    const fetchMock = jest
      .fn()
      .mockResolvedValueOnce(new Response('{"switches":[]}', { status: 200 }))
      .mockResolvedValueOnce(new Response('{"effectiveValue":"true"}', { status: 200 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    global.fetch = fetchMock;
    const { GET, PUT, DELETE } = await import('@/app/api/platform/switches/[[...path]]/route');

    expect((await GET(new NextRequest(`${origin}/api/platform/switches`), context())).status).toBe(200);
    expect((await PUT(write('PUT', 'a_key', '{"value":"true"}'), context(['a_key']))).status).toBe(200);
    expect((await DELETE(write('DELETE', 'a_key', '{"reason":"r"}'), context(['a_key']))).status).toBe(204);

    const calls = fetchMock.mock.calls.map(([url, init]) => [url, init.method, init.headers.Authorization, init.body]);
    expect(calls).toEqual([
      ['http://localhost:5001/api/v1/founder/switches', 'GET', 'Bearer tok', undefined],
      ['http://localhost:5001/api/v1/founder/switches/a_key', 'PUT', 'Bearer tok', '{"value":"true"}'],
      ['http://localhost:5001/api/v1/founder/switches/a_key', 'DELETE', 'Bearer tok', '{"reason":"r"}'],
    ]);
  });

  it('wc219_fs_ui_20 passes a refusal of the Business Platform through and answers 503 when it is unreachable', async () => {
    const { PUT } = await import('@/app/api/platform/switches/[[...path]]/route');
    global.fetch = jest.fn().mockResolvedValue(new Response('{"code":"step_up_required"}', { status: 403 }));
    const refused = await PUT(write('PUT', 'a_key', '{}'), context(['a_key']));
    expect(refused.status).toBe(403);
    expect(await refused.json()).toEqual({ code: 'step_up_required' });

    jest.spyOn(console, 'error').mockImplementation();
    global.fetch = jest.fn().mockRejectedValue(new Error('down'));
    expect((await PUT(write('PUT', 'a_key', '{}'), context(['a_key']))).status).toBe(503);
  });

  it('wc219_fs_ui_21 answers 400 for a missing or oversized body and 404 for any other path', async () => {
    global.fetch = jest.fn();
    const { PUT, GET } = await import('@/app/api/platform/switches/[[...path]]/route');

    expect((await PUT(write('PUT', 'a_key'), context(['a_key']))).status).toBe(400);
    expect(
      (await PUT(write('PUT', 'a_key', JSON.stringify({ reason: 'x'.repeat(9000) })), context(['a_key']))).status
    ).toBe(400);
    expect((await GET(new NextRequest(`${origin}/api/platform/switches/a_key`), context(['a_key']))).status).toBe(404);
    expect(global.fetch).not.toHaveBeenCalled();
    expect(founderSwitchRouteAllowed('PUT', ['../admin'])).toBe(false);
    expect(founderSwitchRouteAllowed('PUT', ['a', 'b'])).toBe(false);
    expect(founderSwitchRouteAllowed('POST', ['a_key'])).toBe(false);
    expect(founderSwitchRouteAllowed('DELETE', ['a_key'])).toBe(true);
  });
});

describe('founder switches contract', () => {
  // The shape the Business Platform promises in the shared WC-219 switch contract.
  const contract = {
    environment: 'demo',
    switches: [
      {
        key: 'dma_website_hosting_model',
        title: 'Website hosting',
        group: 'Models',
        kind: 'enum',
        options: ['UNDECIDED', 'WAOOAW_HOSTED_STATIC'],
        recommended: 'WAOOAW_HOSTED_STATIC',
        effectiveValue: 'UNDECIDED',
        baseValue: 'UNDECIDED',
        runtimeValue: null,
        source: 'settings',
        locked: false,
        lockedReason: null,
        appliesLive: false,
        needs: [{ text: 'Founder decision on hosting', hard: false, met: null }],
        changedBy: null,
        changedAt: null,
      },
      { key: 'broken' },
    ],
  };

  it('wc219_fs_ui_22 reads the list of the contract and drops an entry that is not a switch', () => {
    const list = parseSwitchList(contract);

    expect(list?.environment).toBe('demo');
    expect(list?.switches).toHaveLength(1);
    expect(list?.switches[0]).toMatchObject({
      kind: 'enum',
      recommended: 'WAOOAW_HOSTED_STATIC',
      needs: [{ hard: false, met: null }],
    });
    expect(parseSwitchList(null)).toBeNull();
  });

  it('wc219_fs_ui_23 reads the group names of the contract case-insensitively and keeps unknown ones last', () => {
    const base = parseSwitchList(contract)?.switches[0];
    const groups = groupSwitches([
      { ...(base as NonNullable<typeof base>), key: 'a', group: 'ADS_AND_MONEY' },
      { ...(base as NonNullable<typeof base>), key: 'b', group: 'whatever' },
      { ...(base as NonNullable<typeof base>), key: 'c', group: '' },
      { ...(base as NonNullable<typeof base>), key: 'd', group: 'messaging-and-email' },
    ]);

    expect(groups.map((group) => group.title)).toEqual(['Ads and money', 'Messaging and email', 'whatever', 'Other']);
  });

  it('wc219_fs_ui_24 maps every refusal code of the contract to plain words', () => {
    expect(problemFrom(403, { code: 'step_up_required' }).kind).toBe('step_up');
    expect(problemFrom(422, { code: 'acknowledge_needs' }).kind).toBe('acknowledge');
    expect(
      problemFrom(409, { code: 'needs_not_met', needs: [{ text: 'k', hard: true, met: false }] }).unmet
    ).toHaveLength(1);
    expect(problemFrom(422, { code: 'value_not_allowed' }).message).toMatch(/not allowed/);
    expect(problemFrom(401, null).message).toMatch(/Sign in/);
    expect(problemFrom(500, {}).message).toMatch(/could not be saved/);
  });
});
