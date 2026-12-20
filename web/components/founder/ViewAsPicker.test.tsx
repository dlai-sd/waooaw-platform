// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ViewAsPicker } from './ViewAsPicker';

const registrationId = '7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11';
const customer = {
  registrationId,
  displayName: 'Priya Sharma',
  maskedEmail: 'p***@example.com',
  maskedMobile: null,
  status: 'REGISTERED',
  lastActiveAt: '2026-12-20T08:00:00Z',
};
const assign = jest.fn();
const originalLocation = window.location;

beforeEach(() => {
  assign.mockClear();
  Object.defineProperty(window, 'location', { configurable: true, value: { assign } });
});

afterEach(() => {
  Object.defineProperty(window, 'location', { configurable: true, value: originalLocation });
  (global as { fetch?: typeof fetch }).fetch = undefined;
});

test('says the switch is off and links to it, and offers no customer', () => {
  render(<ViewAsPicker name="" picker={{ kind: 'ready', switchOn: false, customers: [], nextCursor: null }} />);

  expect(screen.getByRole('heading', { name: 'View as customer', level: 1 })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Turn it on in Feature switches' })).toHaveAttribute(
    'href',
    '/founder/switches?switch=founder_view_as_enabled'
  );
  expect(screen.queryByRole('button', { name: 'View as customer' })).not.toBeInTheDocument();
});

test('says plainly when the list could not be read', () => {
  render(<ViewAsPicker name="" picker={{ kind: 'unavailable' }} />);

  expect(screen.getByRole('status')).toHaveTextContent('could not be read');
});

test('lists registered customers with masked details only and starts a view for the chosen one', async () => {
  const fetchMock = jest.fn().mockResolvedValue({ ok: true, json: async () => ({ viewing: true }) } as Response);
  global.fetch = fetchMock;
  render(
    <ViewAsPicker name="Pri" picker={{ kind: 'ready', switchOn: true, customers: [customer], nextCursor: 'next-1' }} />
  );

  expect(screen.getByText('Priya S.')).toBeInTheDocument();
  expect(screen.getByText('p***@example.com')).toBeInTheDocument();
  expect(screen.queryByText('Priya Sharma')).not.toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Next customers' })).toHaveAttribute(
    'href',
    '/founder/view-as?name=Pri&cursor=next-1'
  );

  fireEvent.click(screen.getByRole('button', { name: 'View as customer' }));

  await waitFor(() => expect(assign).toHaveBeenCalledWith('/professionals/mine'));
  const [url, init] = fetchMock.mock.calls[0];
  expect(url).toBe('/api/view-as');
  expect(JSON.parse(init.body)).toEqual({ registrationId, label: 'Priya S. · p***@example.com' });
});

test('tells the Founder when the view did not start', async () => {
  global.fetch = jest.fn().mockResolvedValue({ ok: false, json: async () => ({}) } as Response);
  render(<ViewAsPicker name="" picker={{ kind: 'ready', switchOn: true, customers: [customer], nextCursor: null }} />);

  fireEvent.click(screen.getByRole('button', { name: 'View as customer' }));

  expect(await screen.findByRole('alert')).toHaveTextContent('did not start');
  expect(assign).not.toHaveBeenCalled();
});
