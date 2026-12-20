// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

// Arrow-key movement over the tiles as they are drawn: the next tile in the pressed direction, by where each tile sits.

export type Spot = { pieceId: string; x: number; y: number; width: number; height: number };
export type MoveKey = 'ArrowLeft' | 'ArrowRight' | 'ArrowUp' | 'ArrowDown' | 'Home' | 'End';

export const isMoveKey = (key: string): key is MoveKey =>
  key === 'ArrowLeft' ||
  key === 'ArrowRight' ||
  key === 'ArrowUp' ||
  key === 'ArrowDown' ||
  key === 'Home' ||
  key === 'End';

const centreOf = (spot: Spot) => ({ x: spot.x + spot.width / 2, y: spot.y + spot.height / 2 });

// Home and End go to the first and last tile in reading order. An arrow goes to the nearest tile that lies in that direction (the
// off-axis distance counts double, so a tile straight ahead beats one far to the side); at an edge it stays where it is.
export function nextSpot(spots: readonly Spot[], fromId: string | null, key: MoveKey): string | null {
  if (!spots.length) return null;
  const reading = [...spots].sort((a, b) => a.y - b.y || a.x - b.x);
  if (key === 'Home') return reading[0].pieceId;
  if (key === 'End') return reading[reading.length - 1].pieceId;
  const from = spots.find((spot) => spot.pieceId === fromId);
  if (!from) return reading[0].pieceId;
  const origin = centreOf(from);
  let best: { id: string; cost: number } | null = null;
  for (const spot of spots) {
    if (spot.pieceId === from.pieceId) continue;
    const point = centreOf(spot);
    const dx = point.x - origin.x;
    const dy = point.y - origin.y;
    const ahead = key === 'ArrowRight' ? dx : key === 'ArrowLeft' ? -dx : key === 'ArrowDown' ? dy : -dy;
    const aside = key === 'ArrowRight' || key === 'ArrowLeft' ? Math.abs(dy) : Math.abs(dx);
    // A tile beside the current one (not ahead of it) is not in that direction.
    if (ahead <= 1) continue;
    const cost = ahead + aside * 2;
    if (!best || cost < best.cost) best = { id: spot.pieceId, cost };
  }
  return best ? best.id : from.pieceId;
}
