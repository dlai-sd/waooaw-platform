// Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.7, §6.8 (WC220-R036, WC220-R048)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063, C-065

// GET api/v1/founder/trial-economics?cohort=<week> answers { switchOn, trialEconomics }. The board is read, never typed: every figure
// comes from the Business Platform read model, and a measure the server marks unreadable is shown as such (a small cohort has no
// percentage). The parser keeps only the fields the board draws, so agency money, credentials, tokens, per-customer ad spend and
// customer text can never reach the page even if a server were to send them (redaction, R036). Unknown fields are ignored.

// A metric is { readable, reason, value, paise }: `paise` for money, `value` for a ratio (or the months of a payback).
export type Measure = { readable: boolean; paise: number | null; value: number | null; reason: string };
export type TrancheSpend = { tranche: string; settledPaise: number; trials: number };
export type EconomicsCut = {
  key: string;
  trials: number;
  hires: number;
  enoughToRead: boolean;
  acquisitionCost: Measure;
  conversion: Measure;
  costPerHire: Measure;
  payback: Measure;
};
export type CeilingUse = {
  enabled: boolean;
  paused: boolean;
  ceilingPaise: number | null;
  remainingTodayPaise: number | null;
  firstSlicePaise: number | null;
  queued: number;
  releasedNotBegun: number;
};
export type FunnelRow = { event: string; step: string; pathTag: string; count: number };
export type TrialEconomics = {
  cohortWeek: string;
  trialsStarted: number;
  minimumToRead: number;
  costViewAvailable: boolean;
  acquisitionCost: Measure;
  spreadMin: Measure;
  spreadMax: Measure;
  conversion: Measure;
  costPerHire: Measure;
  payback: Measure;
  tranches: TrancheSpend[];
  byDomain: EconomicsCut[];
  pathCutNote: string;
  funnel: FunnelRow[];
  ceiling: CeilingUse;
  packHealth: string[];
  calibration: string;
};

export type BoardState =
  | { kind: 'ok'; data: TrialEconomics }
  | { kind: 'switch-off' }
  | { kind: 'not-available-yet' }
  | { kind: 'error' };

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const finite = (value: unknown): number | null => (typeof value === 'number' && Number.isFinite(value) ? value : null);
const list = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);
const text = (value: unknown): string => (typeof value === 'string' ? value : '');

export const unreadable = (reason = 'NOT_AVAILABLE'): Measure => ({
  readable: false,
  paise: null,
  value: null,
  reason,
});

// Readable only when the server says so and carries a number.
export function readMeasure(raw: unknown): Measure {
  if (!isRecord(raw)) return unreadable();
  const paise = finite(raw.paise);
  const value = finite(raw.value);
  if (raw.readable !== true || (paise === null && value === null))
    return unreadable(text(raw.reason) || 'NOT_AVAILABLE');
  return { readable: true, paise, value, reason: '' };
}

function readCut(raw: unknown): EconomicsCut[] {
  if (!isRecord(raw)) return [];
  const key = text(raw.key ?? raw.domainTag ?? raw.domain);
  if (!key) return [];
  return [
    {
      key,
      trials: finite(raw.trialsStarted ?? raw.trials) ?? 0,
      hires: finite(raw.hires) ?? 0,
      enoughToRead: raw.enoughToRead === true,
      acquisitionCost: readMeasure(raw.acquisitionCostPerTrial),
      conversion: readMeasure(raw.conversion),
      costPerHire: readMeasure(raw.costPerHire),
      payback: readMeasure(raw.paybackMonths ?? raw.payback),
    },
  ];
}

function readTranches(value: unknown): TrancheSpend[] {
  if (isRecord(value))
    return Object.entries(value).flatMap(([tranche, paise]) =>
      finite(paise) === null ? [] : [{ tranche, settledPaise: paise as number, trials: 0 }]
    );
  return list(value).flatMap((raw): TrancheSpend[] => {
    if (!isRecord(raw)) return [];
    const paise = finite(raw.settledPaise);
    return typeof raw.tranche === 'string' && paise !== null
      ? [{ tranche: raw.tranche, settledPaise: paise, trials: finite(raw.trials) ?? 0 }]
      : [];
  });
}

// The answer of the endpoint: `switchOn: false` is an honest "not switched on", and an answer with none of the board's own fields
// is not a board.
export function readBoard(json: unknown): BoardState {
  if (!isRecord(json)) return { kind: 'error' };
  if (json.switchOn === false) return { kind: 'switch-off' };
  const root = isRecord(json.trialEconomics) ? json.trialEconomics : null;
  if (!root || !('trialsStarted' in root || 'acquisitionCostPerTrial' in root || 'ceiling' in root))
    return { kind: 'error' };
  return { kind: 'ok', data: parseTrialEconomics(root) };
}

export function parseTrialEconomics(root: Record<string, unknown>): TrialEconomics {
  const ceiling = isRecord(root.ceiling) ? root.ceiling : {};
  return {
    cohortWeek: text(root.cohortWeek),
    trialsStarted: finite(root.trialsStarted) ?? 0,
    minimumToRead: finite(root.minimumToRead) ?? 0,
    costViewAvailable: root.costViewAvailable !== false,
    acquisitionCost: readMeasure(root.acquisitionCostPerTrial),
    spreadMin: readMeasure(root.acquisitionCostSpreadMin),
    spreadMax: readMeasure(root.acquisitionCostSpreadMax),
    conversion: readMeasure(root.conversion),
    costPerHire: readMeasure(root.costPerHire),
    payback: readMeasure(root.paybackMonths ?? root.payback),
    tranches: readTranches(root.spendByTranche ?? root.byTranche),
    byDomain: list(root.byDomain).flatMap(readCut),
    pathCutNote: text(root.pathCutNote),
    funnel: list(root.funnel).flatMap((raw): FunnelRow[] =>
      isRecord(raw) && typeof raw.event === 'string'
        ? [{ event: raw.event, step: text(raw.step), pathTag: text(raw.pathTag), count: finite(raw.count) ?? 0 }]
        : []
    ),
    ceiling: {
      enabled: ceiling.enabled === true,
      paused: ceiling.paused === true,
      ceilingPaise: finite(ceiling.ceilingPaise),
      remainingTodayPaise: finite(ceiling.remainingTodayPaise),
      firstSlicePaise: finite(ceiling.firstSlicePaise),
      queued: finite(ceiling.queued) ?? 0,
      releasedNotBegun: finite(ceiling.releasedNotBegun) ?? 0,
    },
    packHealth: list(root.packHealth).flatMap((item) => (typeof item === 'string' ? [item] : [])),
    calibration: text(root.calibration),
  };
}

export type TrialSwitch = { key: string; title: string; value: string; on: boolean | null };

// The switches that govern the trial, from the Founder switches list: the key says what it is, and none is named here.
export function trialSwitches(source: unknown): TrialSwitch[] {
  const items = isRecord(source) && Array.isArray(source.switches) ? source.switches : [];
  return items.flatMap((raw): TrialSwitch[] => {
    if (!isRecord(raw) || typeof raw.key !== 'string' || !/trial/i.test(raw.key)) return [];
    const value = text(raw.effectiveValue);
    return [
      {
        key: raw.key,
        title: text(raw.title) || raw.key,
        value,
        on: value === 'true' ? true : value === 'false' ? false : null,
      },
    ];
  });
}

const weekPattern = /^\d{4}-W\d{2}$/;
export const validCohort = (value: string | undefined): string | undefined =>
  value && weekPattern.test(value) ? value : undefined;
