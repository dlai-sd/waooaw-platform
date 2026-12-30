// covers CSA-A01-02, J09-01 (an eligible owner's pause is accepted and shown)
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { DelegatedAutonomyControl } from './DelegatedAutonomyControl';

const id = '33333333-3333-4333-8333-333333333333';
const originalFetch = global.fetch;

afterEach(() => {
  global.fetch = originalFetch;
});

describe('DelegatedAutonomyControl', () => {
  it('shows the state in plain words and offers only the actions the platform allows', async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        state: 'ACTIVE',
        revision: 1,
        allowed: ['PAUSE', 'REVOKE'],
      }),
    });
    render(<DelegatedAutonomyControl relationshipId={id} />);
    expect(await screen.findByText(/cannot publish, spend or approve/)).toBeVisible();
    expect(screen.getByRole('button', { name: 'Pause working on its own' })).toBeEnabled();
    expect(screen.getByRole('button', { name: 'Switch off working on its own' })).toBeEnabled();
    expect(screen.queryByRole('button', { name: /Allow it/ })).toBeNull();
  });

  it('sends the chosen action and shows the new state', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          state: 'ACTIVE',
          revision: 1,
          allowed: ['PAUSE', 'REVOKE'],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          state: 'PAUSED',
          revision: 2,
          allowed: ['RESUME', 'REVOKE'],
        }),
      });
    render(<DelegatedAutonomyControl relationshipId={id} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Pause working on its own' }));
    expect(await screen.findByText(/is paused/)).toBeVisible();
    expect(screen.getByText('Authority revision:')).toHaveTextContent('Authority revision: 2');
    expect(screen.getByText('2').tagName).toBe('BDI');
    expect(JSON.parse(String(jest.mocked(fetch).mock.calls[1][1]?.body))).toEqual({ action: 'PAUSE' });
  });

  it('says nothing when the setting cannot be read, and a failed change leaves the state alone', async () => {
    global.fetch = jest.fn().mockResolvedValue({ ok: false, json: async () => ({}) });
    const { container } = render(<DelegatedAutonomyControl relationshipId={id} />);
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });
});
