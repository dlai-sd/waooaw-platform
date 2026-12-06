// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R014, R015, R017
// Constitutional basis: C-048, C-049, C-063
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import type { BusinessRow, WbPage } from '@/lib/workbench/types';
import { BusinessPanel, TunePanel } from './ToolPanels';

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

  it('lets the customer correct a given field from its row, sending the field id so the line is replaced', async () => {
    const add = jest.fn(async () => true);
    render(
      <BusinessPanel
        evidence={{ lines: [], platforms: [] }}
        onAdd={add}
        rows={[
          {
            ...row('location', 'Primary location', true),
            detail: 'Kothrud, Pune',
            fieldId: 'location',
            confirmed: false,
          },
        ]}
      />
    );
    expect(screen.getByText(/Kothrud, Pune · waits for your approval/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Change' }));
    const box = screen.getByRole('textbox', { name: 'Change Primary location' });
    fireEvent.change(box, { target: { value: 'Baner, Pune' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Save' }));
    });

    expect(add).toHaveBeenCalledWith('Primary location', 'Baner, Pune', 'location');
  });

  it('lets the customer answer whether the business is on a platform from its own row', () => {
    const answer = jest.fn(async () => true);
    render(
      <BusinessPanel
        evidence={{ lines: [], platforms: [] }}
        onAdd={async () => true}
        onAnswerPlatform={answer}
        rows={[{ ...row('platform:p1', 'Facebook', false), addPrefix: null, platformId: 'p1' }]}
      />
    );
    const group = screen.getByRole('group', { name: 'Is your business on Facebook?' });
    fireEvent.click(within(group).getByRole('button', { name: 'Not on it' }));
    fireEvent.click(within(group).getByRole('button', { name: 'We are on it' }));
    expect(answer.mock.calls).toEqual([
      ['p1', 'NOT_PRESENT'],
      ['p1', 'PRESENT'],
    ]);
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

  it('does not list an empty profile page as waiting for the customer', () => {
    const page = (id: string, rows: number): WbPage => ({
      id,
      kind: 'profile',
      title: id,
      file: `${id}.md`,
      text: '',
      state: 'draft',
      version: 1,
      lockedVersion: 0,
      readOnly: false,
      itemIds: [],
      rows,
    });
    render(
      <TunePanel
        onDecide={() => undefined}
        onOpenPage={() => undefined}
        pages={[page('Sources', 0), page('Audience', 2)]}
        tuning={[]}
      />
    );

    expect(screen.getByRole('button', { name: 'Audience' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Sources' })).not.toBeInTheDocument();
  });
});
