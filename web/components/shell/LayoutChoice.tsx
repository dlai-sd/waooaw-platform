'use client';

// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { appearanceEvent, defaultLayout, type Layout } from '@/lib/skin';

const LayoutContext = createContext<Layout>(defaultLayout);

// The server reads the four layout cookies, so the first render already matches the person's choice. A change made in the
// look-and-feel panel or a top-bar button arrives as an event and updates every screen part at once.
export function LayoutChoiceProvider({ children, initial }: { children: ReactNode; initial?: Partial<Layout> }) {
  const [layout, setLayout] = useState<Layout>({ ...defaultLayout, ...initial });
  useEffect(() => {
    function sync(event: Event) {
      const next = (event as CustomEvent<{ layout?: Partial<Layout> }>).detail?.layout;
      if (next) setLayout({ ...defaultLayout, ...next });
    }
    window.addEventListener(appearanceEvent, sync);
    return () => window.removeEventListener(appearanceEvent, sync);
  }, []);
  return <LayoutContext.Provider value={layout}>{children}</LayoutContext.Provider>;
}

export function useLayoutChoice(): Layout {
  return useContext(LayoutContext);
}
