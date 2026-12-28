import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { AskForHelp } from './AskForHelp';

// Authored with the implementation; executed in the consolidated verification phase.
describe('AskForHelp', () => {
  afterEach(() => jest.restoreAllMocks());

  it('is absent without a relationship', () => {
    const { container } = render(<AskForHelp relationshipId={null} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('sends one structured request for the relationship and shows it was recorded', async () => {
    const fetchMock = jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 200 }));
    render(<AskForHelp relationshipId="rel-1" />);
    fireEvent.click(screen.getByRole('button', { name: /ask for help/i }));
    await waitFor(() => expect(screen.getByText('Help request recorded')).toBeInTheDocument());
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/escalation',
      expect.objectContaining({ method: 'POST', body: JSON.stringify({ relationshipId: 'rel-1' }) }),
    );
  });

  it('says plainly when it was not recorded and allows another try', async () => {
    jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 404 }));
    render(<AskForHelp relationshipId="rel-1" />);
    fireEvent.click(screen.getByRole('button', { name: /ask for help/i }));
    await waitFor(() => expect(screen.getByText('Not recorded. Try again.')).toBeInTheDocument());
    expect(screen.getByRole('button')).not.toBeDisabled();
  });
});
