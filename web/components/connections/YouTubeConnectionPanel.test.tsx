// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R004, WC199-R005, WC199-R006, WC199-R013
// Constitutional basis: C-026, C-059, C-063

import { fakeResponse } from '@/lib/pricing-admin-test-data';
import type { ProviderConnection } from '@/lib/provider-connections-client';
import { fireEvent, render, screen } from '@testing-library/react';
import { YouTubeConnectionPanel } from './YouTubeConnectionPanel';
import { navigateTo } from './navigate';

jest.mock('./navigate', () => ({
  ...jest.requireActual('./navigate'),
  navigateTo: jest.fn(),
}));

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

test('Connect YouTube sends the browser to the Google consent screen', async () => {
  serve({
    'GET ': fakeResponse(200, []),
    'POST /youtube/start': fakeResponse(200, { authorizationUrl: 'https://accounts.google.com/o/oauth2/v2/auth?x=1' }),
  });
  render(<YouTubeConnectionPanel />);

  fireEvent.click(await screen.findByRole('button', { name: 'Connect YouTube' }));

  await screen.findByRole('button', { name: /Opening Google/ });
  expect(navigateTo).toHaveBeenCalledWith('https://accounts.google.com/o/oauth2/v2/auth?x=1');
});

test('Test connection shows the latest videos with their numbers and says what was proved', async () => {
  serve({
    'GET ': fakeResponse(200, [channel]),
    [`POST /youtube/${channel.id}/test`]: fakeResponse(200, {
      connectionId: channel.id,
      channelName: 'Acme Channel',
      verifiedAt: '2027-01-02T10:00:00Z',
      videos: [
        {
          videoId: 'v1',
          title: 'How we bake',
          excerpt: 'A day in the bakery',
          publishedAt: '2027-01-01T08:00:00Z',
          views: 1200,
          likes: null,
          comments: 4,
        },
      ],
    }),
  });
  render(<YouTubeConnectionPanel />);

  fireEvent.click(await screen.findByRole('button', { name: 'Test connection' }));

  expect(await screen.findByText('How we bake')).toBeInTheDocument();
  expect(screen.getByText(/Views 1,200 - Likes Hidden - Comments 4/)).toBeInTheDocument();
  expect(screen.getByText(/Connection works/)).toBeInTheDocument();
});

test('a connection Google no longer accepts offers Reconnect, and a refused test says so in plain words', async () => {
  serve({
    'GET ': fakeResponse(200, [{ ...channel, status: 'NEEDS_REPAIR' }]),
  });
  render(<YouTubeConnectionPanel />);

  expect(await screen.findByRole('button', { name: 'Reconnect YouTube' })).toBeEnabled();
  expect(screen.getByText(/no longer accepts this connection/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Test connection' })).not.toBeInTheDocument();
});

test('Disconnect asks once, then removes the connection', async () => {
  const fetchMock = serve({
    'GET ': fakeResponse(200, [channel]),
    [`POST /youtube/${channel.id}/revoke`]: fakeResponse(204, undefined),
  });
  render(<YouTubeConnectionPanel />);

  fireEvent.click(await screen.findByRole('button', { name: /Disconnect/ }));
  fireEvent.click(screen.getByRole('button', { name: 'Confirm disconnect' }));

  expect(await screen.findByText(/YouTube disconnected/)).toBeInTheDocument();
  expect(fetchMock).toHaveBeenCalledWith(
    `/api/provider-connections/youtube/${channel.id}/revoke`,
    expect.objectContaining({ method: 'POST' })
  );
});
