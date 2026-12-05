// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R014, R015, R017
// Constitutional basis: C-048, C-049, C-063
import { fireEvent, render, screen, within } from '@testing-library/react';
import type { BusinessRow } from '@/lib/workbench/types';
import { BusinessPanel } from './ToolPanels';

const row = (id: string, label: string, given: boolean, required = true): BusinessRow => ({
  id,
  label,
  required,
  given,
  detail: given ? `${label}: given` : '',
  addPrefix: label,
});

describe('BusinessPanel', () => {
  it('runs the digital marketing assessment after the sufficiency check passes and shows the evidence it used', () => {
    const rows = [row('a', 'Business location', true), row('b', 'Website', true, false)];
    render(
      <BusinessPanel
        evidence={{
          lines: [
            'Goal: 40 new patients',
            'Website: https://example.org',
            'Google listing claimed',
            'Posting frequency: 3 a week',
            'Booking by WhatsApp',
            'Repeat patients',
            'PAN: ABCDE1234F',
          ],
          platforms: ['Instagram'],
        }}
        onAdd={async () => true}
        rows={rows}
      />
    );
    const run = screen.getByRole('button', { name: 'Run my digital marketing assessment' });
    expect(run).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: 'Check I have enough' }));
    expect(screen.getByRole('status')).toHaveTextContent('I have enough to assess your digital marketing maturity');
    fireEvent.click(run);

    const report = screen.getByRole('region', { name: 'Digital marketing assessment' });
    expect(within(report).getByRole('heading')).toHaveTextContent(/Digital marketing maturity: [\d.]+ of 10/);
    expect(
      within(report).getByText(/Based on: Website: https:\/\/example\.org · Instagram: present/)
    ).toBeInTheDocument();
    expect(within(report).getByText(/No AI was\s+used/)).toBeInTheDocument();
  });

  it('says what is still missing and keeps the assessment off while something required is missing', () => {
    render(
      <BusinessPanel
        evidence={{ lines: [], platforms: [] }}
        onAdd={async () => true}
        rows={[row('a', 'Business location', false)]}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: 'Check I have enough' }));

    expect(screen.getByRole('status')).toHaveTextContent('Not enough yet. Still needed: Business location.');
    expect(screen.getByRole('button', { name: 'Run my digital marketing assessment' })).toBeDisabled();
  });
});
