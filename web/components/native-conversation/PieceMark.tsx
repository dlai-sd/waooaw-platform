// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import {
  Briefcase,
  CircleHelp,
  Facebook,
  Globe,
  Heart,
  Instagram,
  Languages,
  MapPin,
  MapPinned,
  Mic,
  Plug,
  Repeat,
  ShieldAlert,
  Star,
  Store,
  Swords,
  Tag,
  Target,
  Users,
  Wallet,
  Youtube,
} from 'lucide-react';
import type { ReactElement } from 'react';
import { type WatermarkKey, watermarkKey } from '@/lib/puzzle/watermark';

type IconProps = { size: string };

// Two channels have no icon in the library: small drawings in the same line style.
function GoogleG({ size }: IconProps) {
  return (
    <svg
      fill="none"
      height={size}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="2"
      viewBox="0 0 24 24"
      width={size}
    >
      <title>Google</title>
      <path d="M20.5 12.2A8.5 8.5 0 1 1 17.9 6" />
      <path d="M12 12.2h8.5" />
    </svg>
  );
}

function WhatsApp({ size }: IconProps) {
  return (
    <svg
      fill="none"
      height={size}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="2"
      viewBox="0 0 24 24"
      width={size}
    >
      <title>WhatsApp</title>
      <path d="M3.5 20.5 5 16A8.5 8.5 0 1 1 8 19Z" />
      <path d="M9 8.5c0 3.5 3 6.5 6.5 6.5l1-1.5-2-1-1 .8a3.5 3.5 0 0 1-1.8-1.8l.8-1-1-2Z" />
    </svg>
  );
}

const ICONS: Record<WatermarkKey, (props: IconProps) => ReactElement> = {
  facebook: (p) => <Facebook {...p} />,
  instagram: (p) => <Instagram {...p} />,
  youtube: (p) => <Youtube {...p} />,
  google: (p) => <GoogleG {...p} />,
  whatsapp: (p) => <WhatsApp {...p} />,
  website: (p) => <Globe {...p} />,
  place: (p) => <MapPin {...p} />,
  nearby: (p) => <MapPinned {...p} />,
  offer: (p) => <Store {...p} />,
  people: (p) => <Users {...p} />,
  name: (p) => <Tag {...p} />,
  kind: (p) => <Briefcase {...p} />,
  reason: (p) => <Heart {...p} />,
  language: (p) => <Languages {...p} />,
  voice: (p) => <Mic {...p} />,
  praise: (p) => <Star {...p} />,
  rivals: (p) => <Swords {...p} />,
  fee: (p) => <Wallet {...p} />,
  return: (p) => <Repeat {...p} />,
  claims: (p) => <ShieldAlert {...p} />,
  connect: (p) => <Plug {...p} />,
  track: (p) => <Target {...p} />,
  neutral: (p) => <CircleHelp {...p} />,
};

// The faint icon behind a tile's text. Decoration only: the tile's words carry everything.
export function Watermark({ piece }: { piece: { pieceId: string; label: string } }) {
  const key = watermarkKey(piece);
  return (
    <span aria-hidden="true" className={`nt-wm ${key}`} data-mark={key}>
      {ICONS[key]({ size: '100%' })}
    </span>
  );
}
