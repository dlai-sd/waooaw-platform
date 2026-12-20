// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ViewAsBanner } from './ViewAsBanner';

const answer = (body: object, ok = true) => ({ ok, json: async () => body }) as Response;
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

test('shows nothing to a person who is not viewing a customer', async () => {
  const fetchMock = jest.fn().mockResolvedValue(answer({ viewing: false }));
  global.fetch = fetchMock;

  const { container } = render(<ViewAsBanner />);

  await waitFor(() => expect(fetchMock).toHaveBeenCalledWith('/api/view-as', expect.anything()));
  expect(container).toBeEmptyDOMElement();
});

test('names the customer, says it is read only, and offers the customer pages and a way out', async () => {
  const ends = new Date(Date.now() + 10 * 60_000).toISOString();
  const fetchMock = jest
    .fn()
    .mockResolvedValueOnce(answer({ viewing: true, label: 'Priya S. · p***@example.com', expiresAt: ends }))
    .mockResolvedValueOnce(answer({ viewing: false }));
  global.fetch = fetchMock;

  render(<ViewAsBanner />);

  expect(await screen.findByText(/Viewing as Priya S\. · p\*\*\*@example\.com\./)).toBeInTheDocument();
  expect(screen.getByText(/Read only/)).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'My agents' })).toHaveAttribute('href', '/professionals/mine');
  expect(screen.getByRole('link', { name: 'Billing' })).toHaveAttribute('href', '/billing');

  fireEvent.click(screen.getByRole('button', { name: 'Exit view' }));

  await waitFor(() => expect(assign).toHaveBeenCalledWith('/founder/view-as'));
  expect(fetchMock).toHaveBeenLastCalledWith('/api/view-as', { method: 'DELETE', credentials: 'same-origin' });
});

test('ignores an answer that does not describe a view', async () => {
  global.fetch = jest.fn().mockResolvedValue(answer({ viewing: true, label: 7 }));

  const { container } = render(<ViewAsBanner />);

  await waitFor(() => expect(global.fetch).toHaveBeenCalled());
  expect(container).toBeEmptyDOMElement();
});
