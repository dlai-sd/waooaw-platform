// Implements: architecture/reference/ux/hybrid-visual-system-contract.md §Global Chrome
// Constitutional basis: C-059 (Implementation Traceability)

import Image from 'next/image';
import Link from 'next/link';

// The logo is a small static file served as it is. Going through the image optimizer made the mark hang and show as a
// broken image on Demo (the 96 px WebP request never answered), and nothing here needs resizing.
export const BRAND_LOGO = '/waooaw-platform-logo-256.png';

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link className="brand-link" href="/" aria-label="WAOOAW home">
      <Image alt="" height={compact ? 66 : 108} priority src={BRAND_LOGO} unoptimized width={compact ? 66 : 108} />
      {compact ? <span className="visually-hidden">WAOOAW</span> : null}
    </Link>
  );
}
