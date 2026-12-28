import { render, screen, waitFor } from '@testing-library/react';
import { CorrectionsPanel } from './CorrectionsPanel';
import { correctionsMessages } from '@/lib/corrections-i18n';

// Authored with the implementation; executed in the consolidated verification phase.
const copy = correctionsMessages('en');

describe('CorrectionsPanel', () => {
  afterEach(() => jest.restoreAllMocks());

  it('shows each correction with the old figure, the new one, the reason and whether the owner was told', async () => {
    jest.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({ items: [{ metric: 'weekly_enquiries', unit: 'enquiries', was: 25, now: 15, reason: 'the window was wrong', told: false }] }),
        { status: 200 },
      ),
    );
    render(<CorrectionsPanel copy={copy} relationshipId="rel-1" />);
    await waitFor(() => expect(screen.getByText('the window was wrong')).toBeInTheDocument());
    expect(screen.getByText('25 enquiries')).toBeInTheDocument();
    expect(screen.getByText('15 enquiries')).toBeInTheDocument();
    expect(screen.getByText(copy.notTold)).toBeInTheDocument();
  });

  it('says plainly when nothing was corrected and when it cannot be read', async () => {
    const spy = jest.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response('{"items":[]}', { status: 200 }));
    const { unmount } = render(<CorrectionsPanel copy={copy} relationshipId="rel-1" />);
    await waitFor(() => expect(screen.getByText(copy.empty)).toBeInTheDocument());
    unmount();
    spy.mockResolvedValueOnce(new Response('{}', { status: 404 }));
    render(<CorrectionsPanel copy={copy} relationshipId="rel-1" />);
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(copy.unavailable));
  });
});
