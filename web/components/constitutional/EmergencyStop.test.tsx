// covers P06-01 (the request in flight is not shown as a confirmed stop)
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { announceStopped } from '@/lib/relationship-stopped';
import { EmergencyStop } from './EmergencyStop';

describe('EmergencyStop', () => {
  it('does not claim stop capability without an active target', () => {
    render(<EmergencyStop contractId={null} activeSessionIds={[]} />);
    expect(screen.getByRole('button', { name: 'No active work to stop' })).toBeDisabled();
  });

  it('waits for confirmation before showing stopped', async () => {
    const fetchMock = jest.fn().mockResolvedValue({ ok: true });
    const stopped = jest.fn();
    window.addEventListener('waooaw:relationship-stopped', stopped);
    global.fetch = fetchMock;
    render(<EmergencyStop contractId="contract-1" activeSessionIds={['session-1']} />);

    fireEvent.click(screen.getByRole('button', { name: 'Stop all agent work now' }));
    expect(screen.getByRole('button', { name: 'Stopping active work…' })).toBeDisabled();
    await waitFor(() => expect(screen.getByRole('button', { name: 'Emergency Stop confirmed' })).toBeDisabled());
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(stopped).toHaveBeenCalledTimes(1);
    expect((stopped.mock.calls[0][0] as CustomEvent).detail).toEqual({ relationshipId: 'contract-1' });
    window.removeEventListener('waooaw:relationship-stopped', stopped);
  });

  it('shows a relationship that was already stopped when the page loaded as stopped, before or after it mounts', async () => {
    announceStopped('contract-9');
    render(<EmergencyStop contractId="contract-9" activeSessionIds={[]} />);
    expect(await screen.findByRole('button', { name: 'Emergency Stop confirmed' })).toBeDisabled();

    render(<EmergencyStop contractId="contract-10" activeSessionIds={[]} />);
    act(() => announceStopped('contract-10'));
    expect(await screen.findAllByRole('button', { name: 'Emergency Stop confirmed' })).toHaveLength(2);
  });

  it('lets the runtime halt all known sessions when only contract scope is known', async () => {
    const fetchMock = jest.fn().mockResolvedValue({ ok: true });
    global.fetch = fetchMock;
    render(<EmergencyStop contractId="contract-1" activeSessionIds={[]} />);

    fireEvent.click(screen.getByRole('button', { name: 'Stop all agent work now' }));
    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/emergency-stop',
        expect.objectContaining({
          body: JSON.stringify({ contractId: 'contract-1' }),
        })
      )
    );
  });

  it('does not show confirmation when the stop request fails', async () => {
    const fetchMock = jest.fn().mockResolvedValue({ ok: false });
    global.fetch = fetchMock;
    render(<EmergencyStop contractId="contract-1" activeSessionIds={['session-1']} />);

    fireEvent.click(screen.getByRole('button', { name: 'Stop all agent work now' }));
    await waitFor(() => expect(screen.getByRole('button', { name: 'Stop not confirmed. Try again.' })).toBeEnabled());
  });
});
