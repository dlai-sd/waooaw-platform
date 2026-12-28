import { render, screen, waitFor } from '@testing-library/react';
import { CorrectionsPanel } from './CorrectionsPanel';
import { correctionsMessages } from '@/lib/corrections-i18n';

// Authored with the implementation; executed in the consolidated verification phase.
const copy = correctionsMessages('en');

const reply = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body }) as Response;

describe('CorrectionsPanel', () => {
  const original = global.fetch;
  afterEach(() => {
    global.fetch = original;
  });

  it('shows each correction with the old figure, the new one, the reason and whether the owner was told', async () => {
    global.fetch = jest.fn().mockResolvedValue(
      reply(200, {
        items: [
          {
            metric: 'weekly_enquiries',
            unit: 'enquiries',
            was: 25,
            now: 15,
            reason: 'the window was wrong',
            told: false,
          },
        ],
      })
    );
    render(<CorrectionsPanel copy={copy} relationshipId="rel-1" />);
    await waitFor(() => expect(screen.getByText('the window was wrong')).toBeInTheDocument());
    expect(screen.getByText('25 enquiries')).toBeInTheDocument();
    expect(screen.getByText('15 enquiries')).toBeInTheDocument();
    expect(screen.getByText(copy.notTold)).toBeInTheDocument();
  });

  it('says plainly when nothing was corrected and when it cannot be read', async () => {
    const spy = jest.fn().mockResolvedValueOnce(reply(200, { items: [] }));
    global.fetch = spy;
    const { unmount } = render(<CorrectionsPanel copy={copy} relationshipId="rel-1" />);
    await waitFor(() => expect(screen.getByText(copy.empty)).toBeInTheDocument());
    unmount();
    spy.mockResolvedValueOnce(reply(404, {}));
    render(<CorrectionsPanel copy={copy} relationshipId="rel-1" />);
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(copy.unavailable));
  });
});
