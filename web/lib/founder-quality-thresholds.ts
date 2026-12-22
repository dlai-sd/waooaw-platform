// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.4
// Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R019, WC225-R020, WC225-R022, WC225-R024
// Constitutional basis: C-009, C-049, C-059, C-063, C-065

export type ThresholdEvent = {
  action: string;
  oldValue: number | null;
  newValue: number | null;
  reason: string;
  changedBy: string;
  changedAt: string;
  setVersion: number;
};

export type ThresholdRow = {
  key: string;
  label: string;
  unit: string;
  language: string;
  value: number;
  source: string;
  min: number;
  max: number;
  step: number;
  initial: number;
  basis: string;
  provisional: boolean;
  accepted: boolean;
  perLanguage: boolean;
  direction: 'HIGHER_IS_STRICTER' | 'LOWER_IS_STRICTER';
  lastChange: ThresholdEvent | null;
};

export type ThresholdType = { id: string; rows: ThresholdRow[] };
export type ThresholdFloor = { key: string; label: string; value: string; lockedReason: string };
export type ThresholdList = {
  setVersion: number;
  chainHead: string;
  catalogueDigest: string;
  types: ThresholdType[];
  floors: ThresholdFloor[];
};

export type ThresholdSnapshotReceipt = { digest: string; chainHead: string; setVersion: number };

export type ThresholdChange = {
  method: 'PUT' | 'DELETE' | 'ACCEPT' | 'EXPORT';
  typeId: string;
  key: string;
  language: string;
  title: string;
  value: number | null;
  reason: string;
  requestId: string;
  acknowledgeLoosening: boolean;
};

export type ThresholdProblem = { kind: 'step_up' | 'acknowledge' | 'other'; message: string };

export const allTypes = '*';
export const allLanguages = '*';
export const languageNames: Record<string, string> = {
  '*': 'Every language',
  en: 'English',
  hi: 'Hindi',
  mr: 'Marathi',
};

function text(value: unknown): string | null {
  return typeof value === 'string' ? value : null;
}

function number(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

function parseEvent(value: unknown): ThresholdEvent | null {
  const candidate = value as Record<string, unknown> | null;
  if (!candidate || typeof candidate.action !== 'string') return null;
  return {
    action: candidate.action,
    oldValue: number(candidate.oldValue),
    newValue: number(candidate.newValue),
    reason: text(candidate.reason) ?? '',
    changedBy: text(candidate.changedBy) ?? '',
    changedAt: text(candidate.changedAt) ?? '',
    setVersion: number(candidate.setVersion) ?? 0,
  };
}

function parseRow(value: unknown): ThresholdRow | null {
  const c = value as Record<string, unknown> | null;
  if (!c || typeof c.key !== 'string' || number(c.value) === null) return null;
  return {
    key: c.key,
    label: text(c.label) ?? c.key,
    unit: text(c.unit) ?? '',
    language: text(c.language) ?? allLanguages,
    value: number(c.value) ?? 0,
    source: text(c.source) ?? 'initial',
    min: number(c.min) ?? 0,
    max: number(c.max) ?? 0,
    step: number(c.step) ?? 1,
    initial: number(c.initial) ?? 0,
    basis: text(c.basis) ?? '',
    provisional: c.provisional === true,
    accepted: c.accepted === true,
    perLanguage: c.perLanguage === true,
    direction: c.direction === 'LOWER_IS_STRICTER' ? 'LOWER_IS_STRICTER' : 'HIGHER_IS_STRICTER',
    lastChange: parseEvent(c.lastChange),
  };
}

// Answers null when the body is not the list the Business Platform promises, so the screen says it could not load.
export function parseThresholdList(payload: unknown): ThresholdList | null {
  const body = payload as Record<string, unknown> | null;
  if (!body || !Array.isArray(body.types)) return null;
  const types = body.types.flatMap((entry): ThresholdType[] => {
    const candidate = entry as Record<string, unknown> | null;
    if (!candidate || typeof candidate.professionalTypeId !== 'string' || !Array.isArray(candidate.values)) return [];
    return [{ id: candidate.professionalTypeId, rows: candidate.values.flatMap((row) => parseRow(row) ?? []) }];
  });
  const floors = Array.isArray(body.floors)
    ? body.floors.flatMap((entry): ThresholdFloor[] => {
        const f = entry as Record<string, unknown> | null;
        return f && typeof f.key === 'string'
          ? [
              {
                key: f.key,
                label: text(f.label) ?? f.key,
                value: text(f.value) ?? '',
                lockedReason: text(f.lockedReason) ?? '',
              },
            ]
          : [];
      })
    : [];
  return {
    setVersion: number(body.setVersion) ?? 0,
    chainHead: text(body.chainHead) ?? '',
    catalogueDigest: text(body.catalogueDigest) ?? '',
    types,
    floors,
  };
}

export function parseSnapshotReceipt(payload: unknown): ThresholdSnapshotReceipt | null {
  const body = payload as Record<string, unknown> | null;
  if (!body || typeof body.digest !== 'string' || typeof body.chainHead !== 'string') return null;
  return { digest: body.digest, chainHead: body.chainHead, setVersion: number(body.setVersion) ?? 0 };
}

export function typeLabel(id: string): string {
  if (id === allTypes) return 'All professionals (the default)';
  const words = id.replace(/_/g, ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
}

// "Looser" means asking for less than before, in the direction that makes this value stricter.
export function isLooser(row: ThresholdRow, candidate: number): boolean {
  const looserThan = (reference: number) =>
    row.direction === 'HIGHER_IS_STRICTER' ? candidate < reference : candidate > reference;
  return looserThan(row.value) || looserThan(row.initial);
}

export function allowedValue(row: ThresholdRow, candidate: number): boolean {
  if (!Number.isFinite(candidate) || candidate < row.min || candidate > row.max) return false;
  const steps = (candidate - row.min) / row.step;
  return Math.abs(steps - Math.round(steps)) < 1e-9;
}

export function rangeText(row: ThresholdRow): string {
  return `${row.min} to ${row.max}${row.unit ? ` ${row.unit}` : ''}`;
}

const problemTexts: Record<string, string> = {
  threshold_locked: 'This value is locked and cannot be changed here.',
  value_not_allowed: 'That value is outside the allowed range or step.',
  request_invalid: 'Give a reason of 3 to 300 characters.',
  acknowledge_loosening: 'Tick the box to confirm you mean to ask for less, then save again.',
  request_conflict: 'That request was already used for a different change. Start the change again.',
  step_up_required: 'Confirm your identity again with multi-factor sign-in, then save again.',
};

export function problemFrom(status: number, body: unknown): ThresholdProblem {
  const record = (body ?? {}) as Record<string, unknown>;
  const code = (text(record.code) ?? text(record.error) ?? '').toLowerCase();
  const known = Object.keys(problemTexts).find((name) => code.includes(name));
  if (known === 'step_up_required') return { kind: 'step_up', message: problemTexts[known] };
  if (known === 'acknowledge_loosening') return { kind: 'acknowledge', message: problemTexts[known] };
  if (known) return { kind: 'other', message: problemTexts[known] };
  if (status === 401) return { kind: 'other', message: 'Sign in again to continue.' };
  return { kind: 'other', message: 'The change could not be saved.' };
}

export function asThresholdChange(value: unknown): ThresholdChange | null {
  const c = value as Partial<ThresholdChange> | null;
  if (
    !c ||
    (c.method !== 'PUT' && c.method !== 'DELETE' && c.method !== 'ACCEPT' && c.method !== 'EXPORT') ||
    typeof c.typeId !== 'string' ||
    typeof c.key !== 'string' ||
    typeof c.language !== 'string' ||
    typeof c.title !== 'string' ||
    typeof c.reason !== 'string' ||
    typeof c.requestId !== 'string'
  )
    return null;
  return {
    method: c.method,
    typeId: c.typeId,
    key: c.key,
    language: c.language,
    title: c.title,
    value: typeof c.value === 'number' ? c.value : null,
    reason: c.reason,
    requestId: c.requestId,
    acknowledgeLoosening: c.acknowledgeLoosening === true,
  };
}
