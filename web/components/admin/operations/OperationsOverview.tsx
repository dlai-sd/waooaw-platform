// Implements: work-contracts/WC-179-login-defects.md WC179-R006 step 1
// Constitutional basis: C-023, C-049, C-059, C-063

import type { OverviewView } from '@/lib/operations-client';
import { StatusTile } from './StatusTile';
import { BarChart, type BarItem } from './charts/BarChart';
import { buildTiles, summarize } from './operations-status';

const humanize = (value: string) => value.replaceAll('_', ' ').toLowerCase();

// The overview reports only the signals still open, so "by state" is the open work by kind; closed signals are not
// returned and are not charted.
export function deliveryBars(deliveries: OverviewView['deliveries'] | undefined): BarItem[] {
  return (deliveries ?? []).map((item) => ({
    label: `${humanize(item.channel)} · ${humanize(item.outcome)}`,
    value: item.count,
  }));
}

export function openWorkBars(
  view: Pick<OverviewView, 'openSignals' | 'blockedMessages' | 'unresolvedMessages'>
): BarItem[] {
  return [
    { label: 'Open signals', value: view.openSignals },
    { label: 'Blocked messages', value: view.blockedMessages },
    { label: 'Unresolved messages', value: view.unresolvedMessages },
  ].filter((item) => Number.isFinite(item.value));
}

export function OperationsOverview({ overview }: { overview: OverviewView }) {
  const tiles = buildTiles(overview);
  const summary = summarize(tiles);
  return (
    <div className="ops-dashboard">
      <h3 id="ops-status-heading">What needs your attention</h3>
      <p className="ops-dashboard-headline">{summary.headline}</p>
      <ul aria-labelledby="ops-status-heading" className="ops-tiles">
        {tiles.map((tile) => (
          <StatusTile key={tile.id} tile={tile} />
        ))}
      </ul>
      <div className="ops-charts">
        <BarChart
          items={deliveryBars(overview.deliveries)}
          labelHeading="Channel and outcome"
          title="Urgent alert deliveries, last 24 hours"
          valueHeading="Deliveries"
        />
        <BarChart items={openWorkBars(overview)} labelHeading="Kind" title="Open work, by kind" valueHeading="Items" />
      </div>
    </div>
  );
}
