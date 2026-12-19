// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1, §6.2 (WC220-R059, WC220-R060)
// Constitutional basis: C-001, C-059, C-101

import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { offerTurnKey, readOfferConnection } from './connection-offer';
import { type SourceStatus, readSources } from './sources';

// GET api/v1/relationships/{relationshipId}/workspace/outputs. Every tab state and the Founder switch come from the
// server, never from the browser (R060).

export type TabId = 'induct' | 'goals' | 'operations';
export type TabFact = {
  open: boolean;
  // APPROVED, CONFIRMED, READY, IN_PROGRESS, NOT_STARTED, WAITING: the server's word, mapped to copy by the page.
  state: string;
  hint?: string;
  missing: string[];
  mode?: 'TRIAL' | 'HIRE';
  basicsDone?: number;
  basicsOf?: number;
  proposed?: number;
};
export type OutputsResponse = {
  outputs: OutputDeclaration[];
  tabs: Record<TabId, TabFact>;
  asOf: string;
  switchOn: boolean;
  catalogue?: { componentId: string; componentKind: string }[];
  // What the agent has read, source by source; absent when the server does not say, and then nothing is shown.
  sources?: SourceStatus[];
  // The server heard the owner ask to connect Google (R067): the invitation is then shown once for this turn. Absent means nothing.
  offerConnection?: 'google';
  offerTurn?: string;
};

// The kinds this page can draw (pack 9 section 6.7). A kind that is not named here arrives as its fallback blocks, not as an output.
export const outputCapabilities = 'outputs=PUZZLE:1,GOALS:1,PROFILE:1,PLAN:1,PREVIEW:1,PICTURE:1';

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

export function isDeclaration(value: unknown): value is OutputDeclaration {
  return (
    isRecord(value) &&
    typeof value.outputId === 'string' &&
    typeof value.componentId === 'string' &&
    typeof value.componentKind === 'string' &&
    typeof value.kindVersion === 'number' &&
    isRecord(value.data)
  );
}

// The server answers a tab as its state word (OPEN, APPROVED, CONFIRMED, LOCKED, READY); a richer object is read too.
function readTab(value: unknown, alwaysOpen: boolean): TabFact {
  const tab: Record<string, unknown> =
    typeof value === 'string'
      ? { state: value.toUpperCase(), open: value.toUpperCase() !== 'LOCKED' }
      : isRecord(value)
        ? value
        : {};
  const number = (item: unknown) => (typeof item === 'number' && Number.isFinite(item) ? item : undefined);
  return {
    open: alwaysOpen ? true : tab.open === true,
    state: typeof tab.state === 'string' ? tab.state : 'NOT_STARTED',
    hint: typeof tab.hint === 'string' ? tab.hint : undefined,
    missing: Array.isArray(tab.missing) ? tab.missing.filter((item): item is string => typeof item === 'string') : [],
    mode: tab.mode === 'HIRE' ? 'HIRE' : tab.mode === 'TRIAL' ? 'TRIAL' : undefined,
    basicsDone: number(tab.basicsDone),
    basicsOf: number(tab.basicsOf),
    proposed: number(tab.proposed),
  };
}

// Induction and goals are always open; Operation opens only when the server says so.
export function parseOutputsResponse(json: unknown): OutputsResponse | null {
  if (!isRecord(json) || !Array.isArray(json.outputs)) return null;
  const tabs = isRecord(json.tabs) ? json.tabs : {};
  const flags = isRecord(json.flags) ? json.flags : {};
  const declared = json.outputs.filter(isDeclaration);
  const offerConnection = readOfferConnection(json) ?? undefined;
  const newest = declared.reduce((latest, output) => (output.outputId > latest ? output.outputId : latest), '');
  return {
    outputs: declared,
    tabs: {
      induct: readTab(tabs.induct, true),
      goals: readTab(tabs.goals, true),
      operations: readTab(tabs.operations, false),
    },
    asOf: typeof json.asOf === 'string' ? json.asOf : '',
    switchOn: flags.aiNativeTrialUi === true || json.aiNativeTrialUi === true || json.switchOn === true,
    catalogue: Array.isArray(json.catalogue)
      ? json.catalogue.filter(
          (item): item is { componentId: string; componentKind: string } =>
            isRecord(item) && typeof item.componentId === 'string' && typeof item.componentKind === 'string'
        )
      : undefined,
    sources: Array.isArray(json.sources) ? readSources(json.sources) : undefined,
    ...(offerConnection
      ? {
          offerConnection,
          offerTurn: offerTurnKey(json, newest || (typeof json.asOf === 'string' ? json.asOf : 'latest')),
        }
      : {}),
  };
}

// R059: the second entry shows only while the Founder switch is on and the agent declares the PUZZLE component. A server that
// does not list the catalogue says nothing against the agent, so the switch alone decides and the page itself waits honestly.
export function nativeEntryAvailable(response: OutputsResponse | null): boolean {
  if (!response || !response.switchOn) return false;
  if (response.outputs.some((output) => output.componentKind === 'PUZZLE')) return true;
  return response.catalogue ? response.catalogue.some((entry) => entry.componentKind === 'PUZZLE') : true;
}

// A stale declaration never replaces a newer one: for the same component the newer outputId wins (ids sort by time).
export function mergeDeclaration(outputs: readonly OutputDeclaration[], next: OutputDeclaration): OutputDeclaration[] {
  const current = outputs.find((output) => output.componentId === next.componentId);
  if (current && current.outputId > next.outputId) return [...outputs];
  return [...outputs.filter((output) => output.componentId !== next.componentId), next];
}

export function findByKind(outputs: readonly OutputDeclaration[], kind: string): OutputDeclaration | undefined {
  return outputs.find((output) => output.componentKind === kind);
}
