// Implements: work-contracts/WC-179-login-defects.md WC179-R006 step 1
// Constitutional basis: C-023, C-049, C-059, C-063

import { render, screen, within } from '@testing-library/react';
import type { OverviewView } from '@/lib/operations-client';
import { BarChart, barLength } from './charts/BarChart';
import { OperationsOverview } from './OperationsOverview';

const overview: OverviewView = {
  environment: 'demo',
  whatsApp: 'ACTIVE',
  openSignals: 0,
  blockedMessages: 0,
  unresolvedMessages: 0,
  oldestQueuedMinutes: null,
  oldestBlockedMinutes: null,
  deliveries: [],
  services: [],
  observedAt: '2026-11-28T11:00:00Z',
};

// The charts label the same kinds of work, so tiles are looked up inside the tile list only.
const tile = (name: string) =>
  within(screen.getByRole('list', { name: 'What needs your attention' }))
    .getByText(name)
    .closest('li') as HTMLElement;

describe('operations overview tiles', () => {
  it('labels a quiet platform OK in words and says why each measure matters', () => {
    render(<OperationsOverview overview={overview} />);
    expect(screen.getByText('All clear: nothing needs you right now.')).toBeInTheDocument();
    expect(screen.getAllByText('OK')).toHaveLength(5);
    expect(within(tile('Oldest queued message')).getByText('Nothing queued')).toBeInTheDocument();
    expect(within(tile('Oldest queued message')).getByText(/sending has stalled/)).toBeInTheDocument();
  });

  it('writes Act now and Watch beside the colour, with the figure that caused it', () => {
    render(
      <OperationsOverview
        overview={{
          ...overview,
          blockedMessages: 3,
          oldestBlockedMinutes: 42,
          oldestQueuedMinutes: 1.5,
          unresolvedMessages: 1,
          whatsApp: 'INACTIVE',
          whatsAppReason: 'NOT_ENABLED',
        }}
      />
    );
    const blocked = tile('Blocked messages');
    expect(within(blocked).getByText('Act now')).toBeInTheDocument();
    expect(within(blocked).getByText('3 messages, oldest 42 min')).toBeInTheDocument();
    expect(blocked).toHaveAttribute('data-status', 'act');
    expect(within(tile('Oldest queued message')).getByText('Watch')).toBeInTheDocument();
    expect(within(tile('Unresolved messages')).getByText('Watch')).toBeInTheDocument();
    expect(within(tile('WhatsApp')).getByText('Not active')).toBeInTheDocument();
    expect(within(tile('WhatsApp')).getByText('Reason: not enabled.')).toBeInTheDocument();
    expect(within(tile('Open signals')).getByText('OK')).toBeInTheDocument();
    expect(screen.getByText('1 to act on now, 3 to watch')).toBeInTheDocument();
  });

  it('shows Not known for a value the platform did not report', () => {
    render(<OperationsOverview overview={{ ...overview, blockedMessages: undefined as unknown as number }} />);
    const status = within(tile('Blocked messages')).getByText('Not known', { selector: 'p.ops-tile-status' });
    expect(status).toBeInTheDocument();
  });
});

describe('operations overview charts', () => {
  it('draws a bar per delivery, and no second picture of the numbers the tiles already show', () => {
    render(
      <OperationsOverview
        overview={{
          ...overview,
          openSignals: 2,
          deliveries: [
            { channel: 'operator_page', outcome: 'EMITTED', count: 7 },
            { channel: 'operator_page', outcome: 'FAILED', count: 1 },
          ],
        }}
      />
    );
    const deliveries = screen.getByRole('img', { name: /^Urgent alert deliveries, last 24 hours\./ });
    expect(deliveries.querySelectorAll('.ops-chart-bar')).toHaveLength(2);
    expect(deliveries).toHaveAccessibleName(/Largest: operator page · emitted, 7\./);
    expect(screen.queryByRole('img', { name: /^Open work, by kind\./ })).not.toBeInTheDocument();
    expect(screen.getAllByRole('img')).toHaveLength(1);
  });

  it('says so instead of drawing an empty chart when there are no deliveries', () => {
    render(<OperationsOverview overview={overview} />);
    expect(screen.queryByRole('img', { name: /Urgent alert deliveries/ })).not.toBeInTheDocument();
    expect(screen.getByText('None recorded.')).toBeInTheDocument();
  });
});

describe('BarChart', () => {
  const items = [
    { label: 'Email', value: 10 },
    { label: 'Page', value: 5 },
  ];

  it('gives the chart a name and a data table with the same numbers', () => {
    const { container } = render(<BarChart items={items} title="Sent" valueHeading="Count" />);
    expect(screen.getByRole('img', { name: 'Sent. Bar chart with 2 bars. Largest: Email, 10.' })).toBeInTheDocument();
    const table = screen.getByRole('table', { name: 'Sent, as a table' });
    expect(within(table).getByRole('row', { name: 'Email 10' })).toBeInTheDocument();
    expect(within(table).getByRole('row', { name: 'Page 5' })).toBeInTheDocument();
    expect(container.querySelectorAll('rect.ops-chart-bar')).toHaveLength(2);
  });

  it('scales bars to the largest value and never draws a negative or missing one', () => {
    expect(barLength(10, 10, 380)).toBe(380);
    expect(barLength(5, 10, 380)).toBe(190);
    expect(barLength(1, 1000, 380)).toBe(2);
    expect(barLength(0, 10, 380)).toBe(0);
    expect(barLength(-4, 10, 380)).toBe(0);
    expect(barLength(Number.NaN, 10, 380)).toBe(0);
    expect(barLength(3, 0, 380)).toBe(0);
  });

  it('keeps the chart honest when every value is zero or unusable', () => {
    const { container } = render(
      <BarChart
        items={[
          { label: 'A', value: 0 },
          { label: 'B', value: Number.NaN },
        ]}
        title="Nothing"
      />
    );
    expect(screen.getByRole('img', { name: 'Nothing. Bar chart with 2 bars. Largest: A, 0.' })).toBeInTheDocument();
    for (const bar of container.querySelectorAll('rect.ops-chart-bar')) expect(bar).toHaveAttribute('width', '0');
  });

  it('shows the empty message and no image for no data', () => {
    render(<BarChart empty="No data." items={[]} title="Sent" />);
    expect(screen.getByText('No data.')).toBeInTheDocument();
    expect(screen.queryByRole('img')).not.toBeInTheDocument();
  });
});
