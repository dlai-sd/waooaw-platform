// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R004, WC199-R005, WC199-R013, WC199-R014, WC199-R015
// Constitutional basis: C-026, C-059, C-063

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { fakeResponse } from '@/lib/pricing-admin-test-data';
import type { ProviderConnection, SocialPlatform } from '@/lib/provider-connections-client';
import { navigateTo } from './navigate';
import { SocialAccountsSection } from './SocialAccountsSection';

jest.mock('./navigate', () => ({
  ...jest.requireActual('./navigate'),
  navigateTo: jest.fn(),
}));

const platforms: SocialPlatform[] = [
  {
    platform: 'facebook',
    displayName: 'Facebook',
    connectRoute: 'meta',
    offered: true,
    configured: true,
    capabilities: ['connect', 'publish', 'readperformance', 'readposts', 'revoke'],
  },
  {
    platform: 'instagram',
    displayName: 'Instagram',
    connectRoute: 'meta',
    offered: true,
    configured: true,
    capabilities: ['connect', 'readperformance', 'readposts'],
  },
  {
    platform: 'youtube',
    displayName: 'YouTube',
    connectRoute: 'youtube',
    offered: true,
    configured: true,
    capabilities: ['connect', 'readperformance', 'readposts', 'renew', 'revoke'],
  },
  {
    platform: 'linkedin',
    displayName: 'LinkedIn',
    connectRoute: 'linkedin',
    offered: false,
    configured: false,
    capabilities: ['connect', 'publish', 'renew', 'revoke'],
  },
];

const channel: ProviderConnection = {
  id: '7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a22',
  provider: 'youtube',
  status: 'CONNECTED',
  accountName: 'Acme Channel',
  accountId: 'UCacme',
  scopes: [],
  expiresAt: null,
  connectedAt: '2027-01-01T10:00:00Z',
  lastVerifiedAt: null,
};
const page: ProviderConnection = {
  ...channel,
  id: '7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a33',
  provider: 'meta',
  accountName: 'Acme Bakery Page',
};
const originalFetch = global.fetch;

function serve(routes: Record<string, Response>) {
  const fetchMock = jest.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${String(input).replace('/api/provider-connections', '')}`;
    return routes[key] ?? fakeResponse(404, { code: 'CONNECTION_NOT_FOUND' });
  });
  global.fetch = fetchMock as unknown as typeof fetch;
  return fetchMock;
}

afterEach(() => {
  global.fetch = originalFetch;
  jest.clearAllMocks();
});

test('shows one card per platform the service declares, and says plainly when one cannot be connected yet', async () => {
  serve({ 'GET /platforms': fakeResponse(200, platforms), 'GET ': fakeResponse(200, []) });
  render(<SocialAccountsSection />);

  expect(await screen.findByRole('heading', { name: 'Connect your social accounts' })).toBeInTheDocument();
  for (const name of ['Facebook', 'Instagram', 'YouTube', 'LinkedIn'])
    expect(screen.getByRole('heading', { name })).toBeInTheDocument();
  expect(screen.getByText('Coming soon. I will let you know when this one opens.')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Connect LinkedIn' })).not.toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Connect through Facebook' })).toBeEnabled();
});

test('the page version leaves Facebook to its own publishing section', async () => {
  serve({ 'GET /platforms': fakeResponse(200, platforms), 'GET ': fakeResponse(200, []) });
  render(<SocialAccountsSection skip={['facebook']} />);

  await screen.findByRole('heading', { name: 'YouTube' });
  expect(screen.queryByRole('heading', { name: 'Facebook' })).not.toBeInTheDocument();
});

test('Connect YouTube sends the browser to the Google consent screen', async () => {
  serve({
    'GET /platforms': fakeResponse(200, platforms),
    'GET ': fakeResponse(200, []),
    'POST /youtube/start': fakeResponse(200, { authorizationUrl: 'https://accounts.google.com/o/oauth2/v2/auth?x=1' }),
  });
  render(<SocialAccountsSection />);

  fireEvent.click(await screen.findByRole('button', { name: 'Connect YouTube' }));

  await waitFor(() => expect(navigateTo).toHaveBeenCalledWith('https://accounts.google.com/o/oauth2/v2/auth?x=1'));
});

test('Test connection shows the latest videos with only the numbers the platform gives', async () => {
  serve({
    'GET /platforms': fakeResponse(200, platforms),
    'GET ': fakeResponse(200, [channel]),
    [`POST /youtube/${channel.id}/test`]: fakeResponse(200, {
      connectionId: channel.id,
      platform: 'youtube',
      accountName: 'Acme Channel',
      verifiedAt: '2027-01-02T10:00:00Z',
      posts: [
        {
          postId: 'v1',
          title: 'How we bake',
          excerpt: 'A day in the bakery',
          publishedAt: '2027-01-01T08:00:00Z',
          views: 1200,
          likes: null,
          comments: 4,
          shares: null,
        },
      ],
    }),
  });
  render(<SocialAccountsSection />);

  fireEvent.click(await screen.findByRole('button', { name: 'Test connection' }));

  expect(await screen.findByText('How we bake')).toBeInTheDocument();
  expect(screen.getByText('Views 1,200 - Comments 4')).toBeInTheDocument();
  expect(screen.getByText('Latest 1 video')).toBeInTheDocument();
  expect(screen.getByText(/Connection works/)).toBeInTheDocument();
});

test('a connection the platform no longer accepts offers Reconnect and no Test', async () => {
  serve({
    'GET /platforms': fakeResponse(200, platforms),
    'GET ': fakeResponse(200, [{ ...channel, status: 'NEEDS_REPAIR' }]),
  });
  render(<SocialAccountsSection />);

  expect(await screen.findByRole('button', { name: 'Reconnect YouTube' })).toBeEnabled();
  expect(screen.getByText(/no longer accepts this connection/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Test connection' })).not.toBeInTheDocument();
});

test('a refused test says so in plain words and a refused channel link is explained', async () => {
  serve({
    'GET /platforms': fakeResponse(200, platforms),
    'GET ': fakeResponse(200, [channel]),
    [`POST /youtube/${channel.id}/test`]: fakeResponse(429, { code: 'CONNECTION_QUOTA_REACHED' }),
    'POST /youtube/public': fakeResponse(404, { code: 'CONNECTION_NO_ACCOUNT' }),
  });
  render(<SocialAccountsSection />);

  fireEvent.click(await screen.findByRole('button', { name: 'Test connection' }));
  expect(await screen.findByText(/limit for this platform is reached/)).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText("See any channel's public numbers"), { target: { value: '@nobody' } });
  fireEvent.click(screen.getByRole('button', { name: 'See public numbers' }));
  expect(await screen.findByText(/nothing to connect on that account/)).toBeInTheDocument();
});

test('Instagram reads through the Facebook Page: it can be tested but not disconnected on its own', async () => {
  const fetchMock = serve({
    'GET /platforms': fakeResponse(200, platforms),
    'GET ': fakeResponse(200, [page]),
    [`POST /instagram/${page.id}/test`]: fakeResponse(200, {
      connectionId: page.id,
      platform: 'instagram',
      accountName: 'Acme Bakery Page',
      verifiedAt: '2027-01-02T10:00:00Z',
      posts: [],
    }),
  });
  render(<SocialAccountsSection />);

  const card = (await screen.findByRole('heading', { name: 'Instagram' })).closest('section') as HTMLElement;
  expect(within(card).queryByRole('button', { name: /Disconnect/ })).not.toBeInTheDocument();
  fireEvent.click(within(card).getByRole('button', { name: 'Test connection' }));

  expect(await within(card).findByText('Nothing has been posted here yet.')).toBeInTheDocument();
  expect(fetchMock).toHaveBeenCalledWith(
    `/api/provider-connections/instagram/${page.id}/test`,
    expect.objectContaining({ method: 'POST' })
  );
});

test('Disconnect asks once, then removes the connection through the platform route', async () => {
  const fetchMock = serve({
    'GET /platforms': fakeResponse(200, platforms),
    'GET ': fakeResponse(200, [channel]),
    [`POST /youtube/${channel.id}/revoke`]: fakeResponse(204, undefined),
  });
  render(<SocialAccountsSection />);

  const card = (await screen.findByRole('heading', { name: 'YouTube' })).closest('section') as HTMLElement;
  fireEvent.click(within(card).getByRole('button', { name: /Disconnect/ }));
  fireEvent.click(within(card).getByRole('button', { name: 'Confirm disconnect' }));

  expect(await screen.findByText(/YouTube disconnected/)).toBeInTheDocument();
  expect(fetchMock).toHaveBeenCalledWith(
    `/api/provider-connections/youtube/${channel.id}/revoke`,
    expect.objectContaining({ method: 'POST' })
  );
});

test('public numbers are labelled as public only', async () => {
  serve({
    'GET /platforms': fakeResponse(200, platforms),
    'GET ': fakeResponse(200, []),
    'POST /youtube/public': fakeResponse(200, {
      channelName: 'Public Channel',
      readAt: '2027-01-02T10:00:00Z',
      notice: 'Public numbers only. WAOOAW can read these without a sign-in and cannot post to this channel.',
      posts: [
        {
          postId: 'p1',
          title: 'Open day',
          excerpt: '',
          publishedAt: null,
          views: 50,
          likes: 3,
          comments: 0,
          shares: null,
        },
      ],
    }),
  });
  render(<SocialAccountsSection />);

  fireEvent.change(await screen.findByLabelText("See any channel's public numbers"), {
    target: { value: 'https://www.youtube.com/@public' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'See public numbers' }));

  expect(await screen.findByText(/Public numbers only/)).toBeInTheDocument();
  expect(screen.getByText('Views 50 - Likes 3 - Comments 0')).toBeInTheDocument();
});

test('the section stays out of the way for staff and when the list cannot be read', async () => {
  const fetchMock = serve({ 'GET /platforms': fakeResponse(403, { code: 'CONNECTION_FORBIDDEN' }) });
  const { container, rerender } = render(<SocialAccountsSection staff />);
  expect(container).toBeEmptyDOMElement();
  expect(fetchMock).not.toHaveBeenCalled();

  rerender(<SocialAccountsSection />);
  await waitFor(() => expect(fetchMock).toHaveBeenCalled());
  expect(container).toBeEmptyDOMElement();
});

// WC205-R008: the journey version of the same cards.
test('the journey version explains the three steps and says what I can see and never do, with Coming soon for a platform not open', async () => {
  serve({ 'GET /platforms': fakeResponse(200, platforms), 'GET ': fakeResponse(200, [channel]) });
  render(<SocialAccountsSection journey />);

  expect(await screen.findByRole('heading', { name: 'Connect your accounts' })).toBeInTheDocument();
  expect(screen.getByText('Authorise')).toBeInTheDocument();
  expect(screen.getByText('Verify')).toBeInTheDocument();
  expect(screen.getByText('I work')).toBeInTheDocument();
  expect(screen.getByText(/never shows it to me/)).toBeInTheDocument();

  const youtube = screen.getByRole('heading', { name: 'YouTube' }).closest('section') as HTMLElement;
  expect(youtube).toHaveAttribute('data-state', 'connected');
  expect(youtube).toHaveAttribute('data-platform', 'youtube');
  expect(within(youtube).getByText('Connected')).toBeInTheDocument();
  expect(within(youtube).getByText(/Your channel and video numbers/)).toBeInTheDocument();
  expect(within(youtube).getByText(/Post, edit or delete anything/)).toBeInTheDocument();

  const linkedin = screen.getByRole('heading', { name: 'LinkedIn' }).closest('section') as HTMLElement;
  expect(linkedin).toHaveAttribute('data-state', 'soon');
  expect(within(linkedin).getByText(/Coming soon/)).toBeInTheDocument();
  expect(within(linkedin).queryByRole('list', { name: 'What I can see' })).not.toBeInTheDocument();
});

test('an account that was not connected before the visit is announced once in the conversation', async () => {
  const { subscribeNotices } = await import('@/lib/conversation/notices');
  const posted: string[] = [];
  const stop = subscribeNotices((notice) => posted.push(notice.text));
  serve({ 'GET /platforms': fakeResponse(200, platforms), 'GET ': fakeResponse(200, [page]) });
  render(<SocialAccountsSection journey />);
  await screen.findByRole('heading', { name: 'YouTube' });
  await waitFor(() => expect(screen.getAllByRole('button', { name: 'Test connection' }).length).toBeGreaterThan(0));
  expect(posted).toEqual([]);

  serve({
    'GET /platforms': fakeResponse(200, platforms),
    'GET ': fakeResponse(200, [page, channel]),
    [`POST /facebook/${page.id}/test`]: fakeResponse(200, { accountName: 'Acme Bakery Page', posts: [] }),
  });
  fireEvent.click(screen.getAllByRole('button', { name: 'Test connection' })[0]);

  await waitFor(() => expect(posted).toEqual(['YouTube is connected. I can now see what its card says I can see.']));
  stop();
});
