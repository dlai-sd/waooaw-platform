// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import { connectionCopyCatalogues } from './connection-copy';
import { nativeCopy } from './copy';
import {
  googleLinkOf,
  googleOffered,
  invitationView,
  rememberDismissed,
  startGoogleConnect,
  wasDismissed,
} from './google-connection';
import { parseOutputsResponse } from './outputs';
import { readSources, sourceLine } from './sources';

jest.mock('@/components/connections/navigate', () => ({
  ...jest.requireActual('@/components/connections/navigate'),
  navigateTo: jest.fn(),
}));

const reply = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body }) as Response;
const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((match) => match[1]).sort();

describe('the words of the invitation and the source lines, in three languages', () => {
  const en = connectionCopyCatalogues.en as Record<string, string>;

  it.each(['hi', 'mr'] as const)(
    'has the same keys and placeholders in %s as in English, and is in its own script',
    (language) => {
      const own = connectionCopyCatalogues[language] as Record<string, string>;
      expect(Object.keys(own).sort()).toEqual(Object.keys(en).sort());
      for (const key of Object.keys(en)) {
        expect(placeholders(own[key])).toEqual(placeholders(en[key]));
        expect(own[key].trim().length).toBeGreaterThan(0);
      }
      expect(own.googleInviteSee).toMatch(/[\u0900-\u097F]/);
      expect(own.googleNotNow).not.toBe(en.googleNotNow);
    }
  );

  it('is written in the shared-team voice, never the second person, and says what I only see without a connection', () => {
    for (const text of Object.values(en)) expect(text).not.toMatch(/\byou(?:r|rs|rself)?\b/i);
    for (const language of ['hi', 'mr'] as const)
      for (const text of Object.values(connectionCopyCatalogues[language] as Record<string, string>))
        expect(text).not.toMatch(/(?:^|\s)(?:आप|आपका|आपकी|आपके|तुम्ही|तुमचा|तुमची|तुमचे|तुम)(?=\s|[,।.]|$)/);
    expect(en.googleOnlyPublic).toBe('I only see what is public.');
    expect(en.sourceBlocked).toBe('I could not read that page');
    expect(en.googleInviteSee).toMatch(/reviews and our replies, the calls, the direction requests and our posts/);
    expect(en.googleInviteSee).toMatch(
      /I only read\. I post nothing and spend nothing, and we can disconnect any time\./
    );
  });

  it('is part of the one copy the native page reads, and falls back to English for a language without its own', () => {
    expect(nativeCopy('hi').googleNotNow).toBe(connectionCopyCatalogues.hi?.googleNotNow);
    expect(nativeCopy('ta').googleNotNow).toBe('Not now');
    expect(nativeCopy('en').workspaceTitle).toBeTruthy();
  });
});

describe('reading the sources the server sends', () => {
  it('reads the closed states, the label and the time, in the order given', () => {
    expect(
      readSources([
        { sourceId: 'a', label: ' Our site ', state: 'READ', asOf: '2026-12-18T09:00:00Z' },
        { sourceId: 'b', label: 'Nearby firms', state: 'reading' },
        { sourceId: 'c', label: 'Our page', state: 'CONNECTED' },
        { sourceId: 'd', label: 'A page', state: 'BLOCKED' },
        { sourceId: 'e', label: 'Another page', state: 'NOT_READ' },
      ])
    ).toEqual([
      { sourceId: 'a', label: 'Our site', state: 'READ', asOf: '2026-12-18T09:00:00Z' },
      { sourceId: 'b', label: 'Nearby firms', state: 'READING', asOf: '' },
      { sourceId: 'c', label: 'Our page', state: 'CONNECTED', asOf: '' },
      { sourceId: 'd', label: 'A page', state: 'BLOCKED', asOf: '' },
      { sourceId: 'e', label: 'Another page', state: 'NOT_READ', asOf: '' },
    ]);
  });

  it.each([
    [undefined],
    [null],
    ['x'],
    [{}],
    [[]],
    [[1, null, 'x', { state: 'READ' }, { label: 'L', state: 'WEIRD' }]],
  ])('shows nothing for %j', (value) => {
    expect(readSources(value)).toEqual([]);
  });

  it('keeps the last word for one source and no more than twelve', () => {
    expect(
      readSources([
        { sourceId: 'a', label: 'One', state: 'READING' },
        { sourceId: 'a', label: 'One', state: 'READ' },
      ])
    ).toEqual([{ sourceId: 'a', label: 'One', state: 'READ', asOf: '' }]);
    const many = Array.from({ length: 20 }, (_, index) => ({
      sourceId: `s${index}`,
      label: `Source ${index}`,
      state: 'READ',
    }));
    expect(readSources(many)).toHaveLength(12);
  });

  it('is part of the outputs answer only when the server sends it', () => {
    expect(parseOutputsResponse({ outputs: [], tabs: {} })?.sources).toBeUndefined();
    expect(
      parseOutputsResponse({ outputs: [], tabs: {}, sources: [{ label: 'Our site', state: 'READ' }] })?.sources
    ).toEqual([{ sourceId: 'Our site', label: 'Our site', state: 'READ', asOf: '' }]);
  });

  it('writes a line in the reader’s language, with the time only for what was read', () => {
    const copy = nativeCopy('en');
    expect(
      sourceLine(copy, { sourceId: 'a', label: 'Our site', state: 'READ', asOf: '2026-12-18T09:00:00Z' }, 'en')
    ).toMatch(/^Our site: read · as of .*2026$/);
    expect(
      sourceLine(copy, { sourceId: 'a', label: 'Our site', state: 'READING', asOf: '2026-12-18T09:00:00Z' }, 'en')
    ).toBe('Our site: reading…');
    expect(sourceLine(copy, { sourceId: 'a', label: 'Our site', state: 'READ', asOf: 'soon' }, 'en')).toBe(
      'Our site: read'
    );
  });
});

describe('our Google connection, as the delivered connections list says it', () => {
  it('is connected when read-only access is in place, needs repair when it has to be given again, and is none when revoked or absent', () => {
    expect(googleLinkOf([{ provider: 'google', status: 'CONNECTED' }])).toBe('connected');
    expect(googleLinkOf([{ provider: 'google', status: 'EXPIRING' }])).toBe('connected');
    expect(googleLinkOf([{ provider: 'google', status: 'NEEDS_REPAIR' }])).toBe('repair');
    expect(googleLinkOf([{ provider: 'google', status: 'REVOKED' }])).toBe('none');
    expect(
      googleLinkOf([
        { provider: 'meta', status: 'CONNECTED' },
        { provider: 'youtube', status: 'CONNECTED' },
      ])
    ).toBe('none');
    expect(googleLinkOf([])).toBe('none');
    expect(googleLinkOf({ not: 'a list' })).toBe('unknown');
    expect(googleLinkOf(null)).toBe('unknown');
  });

  it('is offered unless the platform list says plainly that it is not', () => {
    expect(googleOffered(undefined)).toBe(true);
    expect(googleOffered([])).toBe(true);
    expect(googleOffered([{ platform: 'youtube', offered: true }])).toBe(true);
    expect(googleOffered([{ platform: 'google', offered: true, configured: true }])).toBe(true);
    expect(googleOffered([{ platform: 'google', offered: false }])).toBe(false);
  });

  it('shows the card only in the first hello and the goals tab, once a session, and a quiet line otherwise', () => {
    const state = { link: 'none' as const, offered: true };
    const view = (over: Partial<Parameters<typeof invitationView>[0]>) =>
      invitationView({ state, dismissed: false, asked: false, place: 'hello', ...over });
    expect(view({})).toBe('card');
    expect(view({ place: 'goals' })).toBe('card');
    expect(view({ place: 'elsewhere' })).toBe('quiet');
    expect(view({ dismissed: true })).toBe('quiet');
    expect(view({ dismissed: true, place: 'goals' })).toBe('quiet');
    expect(view({ dismissed: true, place: 'elsewhere', asked: true })).toBe('card');
    expect(view({ state: { link: 'unknown', offered: true } })).toBe('card');
    expect(view({ state: { link: 'none', offered: false } })).toBe('none');
    expect(view({ state: { link: 'repair', offered: true } })).toBe('repair');
    expect(view({ state: { link: 'connected', offered: true }, dismissed: true })).toBe('connected');
    expect(view({ state: { link: 'connected', offered: false } })).toBe('connected');
  });

  it('remembers “Not now” for the session only', () => {
    window.sessionStorage.clear();
    expect(wasDismissed()).toBe(false);
    rememberDismissed();
    expect(wasDismissed()).toBe(true);
    window.sessionStorage.clear();
    expect(wasDismissed()).toBe(false);
  });

  it('asks the delivered connect route for the one read-only group and goes only to a secure address', async () => {
    const { navigateTo } = jest.requireMock('@/components/connections/navigate') as { navigateTo: jest.Mock };
    global.fetch = jest.fn(async () =>
      reply(200, { authorizationUrl: 'https://accounts.google.com/o/oauth2/v2/auth?state=s', expiresAt: '' })
    ) as unknown as typeof fetch;

    expect(await startGoogleConnect()).toEqual({ ok: true });

    expect(navigateTo).toHaveBeenCalledWith('https://accounts.google.com/o/oauth2/v2/auth?state=s');
    const [url, init] = jest.mocked(global.fetch).mock.calls[0];
    expect(url).toBe('/api/provider-connections/google/start');
    expect(init).toMatchObject({ method: 'POST' });
    expect(JSON.parse(String(init?.body))).toEqual({ scopeGroup: 'BUSINESS_PROFILE' });
  });

  it.each([
    ['an address that is not secure', 200, { authorizationUrl: 'http://accounts.google.com/auth' }, 'failed'],
    ['no address', 200, {}, 'failed'],
    ['a platform that is not offered', 404, { code: 'CONNECTION_NOT_OFFERED' }, 'unavailable'],
    ['a platform that is not configured', 503, { code: 'CONNECTION_PROVIDER_NOT_CONFIGURED' }, 'unavailable'],
    ['a refusal', 403, { code: 'CONNECTION_FORBIDDEN' }, 'failed'],
  ])('does not leave the page for %s', async (_name, status, body, problem) => {
    const { navigateTo } = jest.requireMock('@/components/connections/navigate') as { navigateTo: jest.Mock };
    navigateTo.mockClear();
    global.fetch = jest.fn(async () => reply(status, body)) as unknown as typeof fetch;

    expect(await startGoogleConnect()).toEqual({ ok: false, problem });
    expect(navigateTo).not.toHaveBeenCalled();
  });

  it('says it failed when the connection cannot even be reached', async () => {
    global.fetch = jest.fn(async () => {
      throw new Error('offline');
    }) as unknown as typeof fetch;

    expect(await startGoogleConnect()).toEqual({ ok: false, problem: 'failed' });
  });
});
