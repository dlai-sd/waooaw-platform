// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches screen, package G)
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

export type SwitchNeed = { text: string; hard: boolean; met: boolean | null };

export type FounderSwitch = {
  key: string;
  title: string;
  group: string;
  kind: 'bool' | 'enum';
  options: string[];
  recommended: string | null;
  effectiveValue: string;
  baseValue: string;
  runtimeValue: string | null;
  source: 'settings' | 'runtime';
  locked: boolean;
  lockedReason: string | null;
  appliesLive: boolean;
  needs: SwitchNeed[];
  changedBy: string | null;
  changedAt: string | null;
};

export type SwitchList = { environment: string; switches: FounderSwitch[] };

export type SwitchChange = {
  method: 'PUT' | 'DELETE';
  key: string;
  title: string;
  value: string;
  reason: string;
  requestId: string;
  acknowledgeNeeds: boolean;
};

export type SwitchProblem = { kind: ProblemKind; message: string; unmet: SwitchNeed[] };
type ProblemKind = 'step_up' | 'acknowledge' | 'other';

export const groupOrder = [
  'Skills',
  'Publishing',
  'Pictures',
  'Ads and money',
  'Messaging and email',
  'Models',
  'Safety',
] as const;

const groupAliases: Record<string, (typeof groupOrder)[number]> = {
  skills: 'Skills',
  publishing: 'Publishing',
  pictures: 'Pictures',
  ads: 'Ads and money',
  adsandmoney: 'Ads and money',
  messaging: 'Messaging and email',
  email: 'Messaging and email',
  messagingandemail: 'Messaging and email',
  models: 'Models',
  safety: 'Safety',
};

const offValues = new Set(['false', 'UNDECIDED', 'NONE']);

export const appliesLiveText = 'Applies now';
export const appliesLaterText = 'Saved; applies at the next deployment';

export function groupTitle(group: string): string {
  const alias = groupAliases[group.toLowerCase().replace(/[^a-z0-9]/g, '')];
  return alias ?? (group.trim() || 'Other');
}

export function isOffValue(value: string): boolean {
  return offValues.has(value);
}

export function valueLabel(value: string): string {
  if (value === 'true') return 'On';
  if (value === 'false') return 'Off';
  if (value === 'UNDECIDED') return 'Undecided (nothing runs)';
  if (value === 'NONE') return 'None (nothing runs)';
  return value;
}

export function unmetHardNeeds(item: FounderSwitch): SwitchNeed[] {
  return item.needs.filter((need) => need.hard && need.met === false);
}

export function openSoftNeeds(item: FounderSwitch): SwitchNeed[] {
  return item.needs.filter((need) => !need.hard && need.met !== true);
}

export function groupSwitches(switches: readonly FounderSwitch[]): { title: string; items: FounderSwitch[] }[] {
  const buckets = new Map<string, FounderSwitch[]>();
  for (const item of switches) {
    const title = groupTitle(item.group);
    buckets.set(title, [...(buckets.get(title) ?? []), item]);
  }
  const known = groupOrder.filter((title) => buckets.has(title));
  const others = [...buckets.keys()].filter((title) => !(groupOrder as readonly string[]).includes(title));
  return [...known, ...others].map((title) => ({ title, items: buckets.get(title) ?? [] }));
}

function text(value: unknown): string | null {
  return typeof value === 'string' ? value : null;
}

function parseNeed(value: unknown): SwitchNeed | null {
  const candidate = value as Record<string, unknown> | null;
  if (!candidate || typeof candidate.text !== 'string') return null;
  return {
    text: candidate.text,
    hard: candidate.hard === true,
    met: typeof candidate.met === 'boolean' ? candidate.met : null,
  };
}

function parseNeeds(value: unknown): SwitchNeed[] {
  return Array.isArray(value) ? value.flatMap((entry) => parseNeed(entry) ?? []) : [];
}

function parseSwitch(value: unknown): FounderSwitch | null {
  const candidate = value as Record<string, unknown> | null;
  if (!candidate || typeof candidate.key !== 'string' || typeof candidate.effectiveValue !== 'string') return null;
  const kind = candidate.kind === 'enum' ? 'enum' : 'bool';
  const options = Array.isArray(candidate.options)
    ? candidate.options.filter((option): option is string => typeof option === 'string')
    : [];
  return {
    key: candidate.key,
    title: text(candidate.title) ?? candidate.key,
    group: text(candidate.group) ?? '',
    kind,
    options: kind === 'bool' ? ['true', 'false'] : options,
    recommended: text(candidate.recommended),
    effectiveValue: candidate.effectiveValue,
    baseValue: text(candidate.baseValue) ?? candidate.effectiveValue,
    runtimeValue: text(candidate.runtimeValue),
    source: candidate.source === 'runtime' ? 'runtime' : 'settings',
    locked: candidate.locked === true,
    lockedReason: text(candidate.lockedReason),
    appliesLive: candidate.appliesLive === true,
    needs: parseNeeds(candidate.needs),
    changedBy: text(candidate.changedBy),
    changedAt: text(candidate.changedAt),
  };
}

// Answers null when the body is not the list the Business Platform promises, so the screen says it could not load.
export function parseSwitchList(payload: unknown): SwitchList | null {
  const body = payload as Record<string, unknown> | null;
  if (!body || !Array.isArray(body.switches)) return null;
  return {
    environment: text(body.environment) ?? '',
    switches: body.switches.flatMap((entry) => parseSwitch(entry) ?? []),
  };
}

const problemTexts: Record<string, string> = {
  switch_locked: 'This switch is locked and cannot be changed here.',
  needs_not_met: 'A required condition is not met yet, so this switch cannot be turned on.',
  acknowledge_needs: 'Tick the box to confirm you know the open conditions, then save again.',
  value_not_allowed: 'That value is not allowed for this switch.',
  step_up_required: 'Confirm your identity again with multi-factor sign-in, then save again.',
};

// Turns an answer of the Business Platform into plain words; the codes are the ones of the shared switch contract.
export function problemFrom(status: number, body: unknown): SwitchProblem {
  const record = (body ?? {}) as Record<string, unknown>;
  const raw = text(record.code) ?? text(record.error) ?? '';
  const code = raw.toLowerCase();
  const known = Object.keys(problemTexts).find((name) => code.includes(name));
  const unmet = parseNeeds(record.needs ?? record.unmetNeeds);
  if (known === 'step_up_required') return { kind: 'step_up', message: problemTexts[known], unmet: [] };
  if (known === 'acknowledge_needs') return { kind: 'acknowledge', message: problemTexts[known], unmet: [] };
  if (known) return { kind: 'other', message: problemTexts[known], unmet };
  if (status === 401) return { kind: 'other', message: 'Sign in again to continue.', unmet: [] };
  return { kind: 'other', message: 'The change could not be saved.', unmet: [] };
}

export function newRequestId(): string {
  return globalThis.crypto.randomUUID();
}

export function asSwitchChange(value: unknown): SwitchChange | null {
  const candidate = value as Partial<SwitchChange> | null;
  if (
    !candidate ||
    (candidate.method !== 'PUT' && candidate.method !== 'DELETE') ||
    typeof candidate.key !== 'string' ||
    typeof candidate.title !== 'string' ||
    typeof candidate.value !== 'string' ||
    typeof candidate.reason !== 'string' ||
    typeof candidate.requestId !== 'string'
  )
    return null;
  return {
    method: candidate.method,
    key: candidate.key,
    title: candidate.title,
    value: candidate.value,
    reason: candidate.reason,
    requestId: candidate.requestId,
    acknowledgeNeeds: candidate.acknowledgeNeeds === true,
  };
}
