// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import type { NativeCopy } from './copy';
import { formatDay } from './trial';

// What the agent has read, source by source, as the Business Platform's outputs answer says it: an optional `sources` array of
//   { sourceId, label, state: READ | CONNECTED | BLOCKED | NOT_READ | READING, asOf }.
// The label is the declaration's own generic word for the source ("Our website", "Nearby ..."); no domain word is written here.
// Parsing is tolerant: a source without a label or with a state this page does not know is left out rather than guessed, and an
// answer with no `sources` shows nothing.

export type SourceState = 'READ' | 'CONNECTED' | 'BLOCKED' | 'NOT_READ' | 'READING';
export type SourceStatus = { sourceId: string; label: string; state: SourceState; asOf: string };

const STATES: readonly SourceState[] = ['READ', 'CONNECTED', 'BLOCKED', 'NOT_READ', 'READING'];
const MOST_SOURCES = 12;

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

export function readSources(value: unknown): SourceStatus[] {
  if (!Array.isArray(value)) return [];
  const bySource = new Map<string, SourceStatus>();
  for (const raw of value) {
    if (!isRecord(raw)) continue;
    const label = typeof raw.label === 'string' ? raw.label.trim().slice(0, 120) : '';
    const state =
      typeof raw.state === 'string' ? STATES.find((item) => item === (raw.state as string).toUpperCase()) : undefined;
    if (!label || !state) continue;
    const sourceId = typeof raw.sourceId === 'string' && raw.sourceId ? raw.sourceId : label;
    bySource.set(sourceId, { sourceId, label, state, asOf: typeof raw.asOf === 'string' ? raw.asOf : '' });
  }
  return [...bySource.values()].slice(0, MOST_SOURCES);
}

const STATE_COPY: Record<SourceState, keyof NativeCopy> = {
  READ: 'sourceRead',
  CONNECTED: 'sourceConnected',
  BLOCKED: 'sourceBlocked',
  NOT_READ: 'sourceNotRead',
  READING: 'sourceReading',
};

export function sourceStateWord(copy: NativeCopy, state: SourceState): string {
  return copy[STATE_COPY[state]] as string;
}

// One plain line: the label, the state in words and, for a source that was read, when.
export function sourceLine(copy: NativeCopy, source: SourceStatus, locale: string): string {
  const line = copy.sourceLine.replace('{label}', source.label).replace('{state}', sourceStateWord(copy, source.state));
  const dated =
    source.asOf &&
    !Number.isNaN(new Date(source.asOf).getTime()) &&
    (source.state === 'READ' || source.state === 'CONNECTED');
  return dated ? `${line} · ${copy.sourceAsOf.replace('{date}', formatDay(source.asOf, locale))}` : line;
}
