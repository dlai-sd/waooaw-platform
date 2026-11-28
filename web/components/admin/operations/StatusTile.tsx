// Implements: work-contracts/WC-179-login-defects.md WC179-R006 step 1
// Constitutional basis: C-023, C-049, C-059, C-063

import { statusLabel, type OverviewTile, type TileStatus } from './operations-status';

const marks: Record<TileStatus, string> = { ok: '●', watch: '▲', act: '■', unknown: '?' };

// Red, amber and green are never the only signal: the status is also written out, with a shape of its own.
export function StatusTile({ tile }: { tile: OverviewTile }) {
  return (
    <li className={`ops-tile ops-tile-${tile.status}`} data-status={tile.status}>
      <p className="ops-tile-title">{tile.title}</p>
      <p className="ops-tile-value">{tile.value}</p>
      <p className="ops-tile-status">
        <span aria-hidden="true">{marks[tile.status]}</span>
        <span className="visually-hidden">Status: </span>
        {statusLabel(tile.status)}
      </p>
      <p className="ops-tile-why">{tile.why}</p>
      <p className="ops-tile-note">{tile.note}</p>
    </li>
  );
}
