import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { AskForHelp } from './AskForHelp';

// Authored with the implementation; executed in the consolidated verification phase.
const reply = (status: number) => ({ ok: status < 400, status, json: async () => ({}) }) as Response;

describe('AskForHelp', () => {
  const original = global.fetch;
  afterEach(() => {
    global.fetch = original;
  });

  it('is absent without a relationship', () => {
    const { container } = render(<AskForHelp relationshipId={null} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('sends one structured request for the relationship and shows it was recorded', async () => {
    const fetchMock = jest.fn().mockResolvedValue(reply(200));
    global.fetch = fetchMock;
    render(<AskForHelp relationshipId="rel-1" />);
    fireEvent.click(screen.getByRole('button', { name: /ask for help/i }));
    await waitFor(() => expect(screen.getByText('Help request recorded')).toBeInTheDocument());
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/escalation',
      expect.objectContaining({ method: 'POST', body: JSON.stringify({ relationshipId: 'rel-1' }) })
    );
  });

  it('says plainly when it was not recorded and allows another try', async () => {
    global.fetch = jest.fn().mockResolvedValue(reply(404));
    render(<AskForHelp relationshipId="rel-1" />);
    fireEvent.click(screen.getByRole('button', { name: /ask for help/i }));
    await waitFor(() => expect(screen.getByText('Not recorded. Try again.')).toBeInTheDocument());
    expect(screen.getByRole('button')).not.toBeDisabled();
  });
});
