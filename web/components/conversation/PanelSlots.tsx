'use client';

// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R005, R006
// Constitutional basis: C-059 (Implementation Traceability)

import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';

export type PanelSlots = {
  relationshipId: string;
  stageTitle: string;
  rail: ReactNode;
  tools: ReactNode;
  aboveComposer: ReactNode;
};

type RegisterSlots = (slots: PanelSlots | null) => void;

// Two contexts on purpose: pages only read the (stable) register function, so publishing slots never re-renders
// the page that publishes them. Only the dock reads the value. Together with the shallow comparison below, a caller
// that builds a new object on every render cannot cause a render loop.
const SlotsValueContext = createContext<PanelSlots | null>(null);
const RegisterSlotsContext = createContext<RegisterSlots>(() => undefined);

function sameSlots(left: PanelSlots | null, right: PanelSlots | null) {
  if (left === right) return true;
  if (!left || !right) return false;
  return (
    left.relationshipId === right.relationshipId &&
    left.stageTitle === right.stageTitle &&
    left.rail === right.rail &&
    left.tools === right.tools &&
    left.aboveComposer === right.aboveComposer
  );
}

export function PanelSlotsProvider({ children }: { children: ReactNode }) {
  const [slots, setSlots] = useState<PanelSlots | null>(null);
  const [register] = useState<RegisterSlots>(
    () => (next: PanelSlots | null) => setSlots((current) => (sameSlots(current, next) ? current : next))
  );
  return (
    <RegisterSlotsContext.Provider value={register}>
      <SlotsValueContext.Provider value={slots}>{children}</SlotsValueContext.Provider>
    </RegisterSlotsContext.Provider>
  );
}

export function usePanelSlots(): PanelSlots | null {
  return useContext(SlotsValueContext);
}

export function useRegisterPanelSlots(slots: PanelSlots | null): void {
  const register = useContext(RegisterSlotsContext);
  useEffect(() => {
    register(slots);
  });
  useEffect(() => () => register(null), [register]);
}
