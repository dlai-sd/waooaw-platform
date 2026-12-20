// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

// The faint icon behind a tile. It is chosen from the tile's own declared id or label (a channel, a page, a kind of fact), never
// from the kind of business, so a second agent with other tiles gets the same icons for the same kinds of fact.

export type WatermarkKey =
  | 'facebook'
  | 'instagram'
  | 'youtube'
  | 'google'
  | 'whatsapp'
  | 'website'
  | 'place'
  | 'nearby'
  | 'offer'
  | 'people'
  | 'name'
  | 'kind'
  | 'reason'
  | 'language'
  | 'voice'
  | 'praise'
  | 'rivals'
  | 'fee'
  | 'return'
  | 'claims'
  | 'connect'
  | 'track'
  | 'neutral';

// The ids the shared induction packs declare.
const byId: Record<string, WatermarkKey> = {
  fb: 'facebook',
  facebook: 'facebook',
  ig: 'instagram',
  instagram: 'instagram',
  yt: 'youtube',
  youtube: 'youtube',
  google: 'google',
  wa: 'whatsapp',
  whatsapp: 'whatsapp',
  site: 'website',
  website: 'website',
  where: 'place',
  near: 'nearby',
  serv: 'offer',
  who: 'people',
  name: 'name',
  kind: 'kind',
  why: 'reason',
  lang: 'language',
  voice: 'voice',
  praise: 'praise',
  rival: 'rivals',
  fee: 'fee',
  rep: 'return',
  claims: 'claims',
  conn: 'connect',
  trk: 'track',
};

// A tile whose id is new to us still gets an icon when its label names a channel or a kind of fact.
const byLabel: readonly (readonly [RegExp, WatermarkKey])[] = [
  [/facebook/i, 'facebook'],
  [/instagram/i, 'instagram'],
  [/youtube/i, 'youtube'],
  [/whatsapp/i, 'whatsapp'],
  [/google/i, 'google'],
  [/website|web ?site|web ?page/i, 'website'],
  [/nearby|near /i, 'nearby'],
  [/where|location|address|area/i, 'place'],
  [/language/i, 'language'],
  [/who |customers?|people|clients?/i, 'people'],
];

export function watermarkKey(piece: { pieceId: string; label: string }): WatermarkKey {
  const id = piece.pieceId.trim().toLowerCase();
  if (Object.prototype.hasOwnProperty.call(byId, id)) return byId[id];
  const hit = byLabel.find(([pattern]) => pattern.test(piece.label));
  return hit ? hit[1] : 'neutral';
}
