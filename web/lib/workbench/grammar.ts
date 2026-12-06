// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R010, R012, R013, R014
// Constitutional basis: C-001, C-002, C-042, C-048, C-063
// Text page grammar: how a platform item reads as a short plain-text page, how an edited page reads back, and the
// deterministic Check for each page kind. Nothing here calls a model or the network.

import type { ItemView, LayerView } from '@/lib/agent-operation';
import type { CheckResult, PageKind } from './types';

const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const POST_LIMIT = 2200;
const PROMISE_WORDS = /guarantee|100%|cure|painless/i;

export const emptyCheck = (): CheckResult => ({ errors: [], warns: [], oks: [] });

// ───────────── trust ─────────────

export type Trust = 'verified' | 'check' | 'computed' | 'mine';

function sourceCount(item: ItemView): number {
  const sources = item.payload?.sources;
  if (Array.isArray(sources)) return sources.length;
  return item.sourceRef ? 1 : 0;
}

// Derived only from fields the platform already holds: who made it, whether it is computed, and how many sources it has.
export function trustOf(item: ItemView): Trust {
  if (item.origin === 'CUSTOMER' || item.authorState === 'CUSTOMER_OWNED' || item.state === 'CUSTOMER_ADDED')
    return 'mine';
  const payload = item.payload ?? {};
  if (payload.computed === true || payload.basis === 'COMPUTED' || /season|solstice|equinox/i.test(item.layer ?? ''))
    return 'computed';
  return sourceCount(item) >= 2 ? 'verified' : 'check';
}

export const trustMark = (trust: Trust): string =>
  trust === 'verified' ? '✓' : trust === 'check' ? '?' : trust === 'computed' ? '◐' : '★';

export const trustWord = (trust: Trust): string =>
  trust === 'verified' ? 'Verified' : trust === 'check' ? 'Check this' : trust === 'computed' ? 'Computed' : 'Mine';

export function sourceWord(item: ItemView): string {
  const trust = trustOf(item);
  if (trust === 'mine') return 'mine';
  if (trust === 'computed') return 'computed';
  const count = sourceCount(item);
  return count >= 2 ? `${count} sources` : '1 source';
}

// ───────────── dates ─────────────

export const monthName = (month: number): string => MONTH_NAMES[month - 1] ?? '';

export function dayOf(date: string): number {
  return Number(date.slice(8, 10));
}

export function shortDate(date: string): string {
  return `${dayOf(date)} ${monthName(Number(date.slice(5, 7)))}`;
}

export function isoDate(year: number, month: number, day: number): string {
  const pad = (value: number) => String(value).padStart(2, '0');
  return `${year}-${pad(month)}-${pad(day)}`;
}

// ───────────── events ─────────────

export type EventRow = { startDate: string; endDate: string; layerLabel: string; name: string; source: string };

export function eventLine(item: ItemView, layers: LayerView[]): string {
  const start = item.startDate ?? '';
  const end = item.endDate ?? start;
  const range = start === end ? `${dayOf(start)}` : `${dayOf(start)}-${dayOf(end)}`;
  const layer = layers.find((candidate) => candidate.layerId === item.layer)?.label ?? item.layer ?? 'Local';
  return `${range} ${monthName(Number(start.slice(5, 7)))} | ${layer} | ${item.title.replace(/^★\s*/, '')} | ${sourceWord(item)}`;
}

export function eventsText(items: ItemView[], layers: LayerView[], month: number): string {
  const header = `# One event per line: date | layer | name | source (${monthName(month)})`;
  return [header, ...items.map((item) => eventLine(item, layers))].join('\n');
}

// Groups: 1 first day, 2 last day, 3 month, 4 layer, 5 name, 6 source.
const EVENT_LINE = /^(\d{1,2})(?:\s*-\s*(\d{1,2}))?\s+([A-Za-z]{3})\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*$/;
const SOURCE_WORD = /^(\d+)\s+sources?$|^computed$|^mine$/i;

export function parseEvents(
  text: string,
  year: number,
  month: number,
  layers: LayerView[]
): { rows: EventRow[]; check: CheckResult } {
  const check = emptyCheck();
  const rows: EventRow[] = [];
  const last = new Date(Date.UTC(year, month, 0)).getUTCDate();
  text.split('\n').forEach((raw, index) => {
    const line = raw.trim();
    if (!line || line.startsWith('#')) return;
    const match = EVENT_LINE.exec(line);
    if (!match) {
      check.errors.push(`Line ${index + 1} is not in the form “date | layer | name | source”.`);
      return;
    }
    const from = Number(match[1]);
    const to = match[2] ? Number(match[2]) : from;
    const layer = layers.find((candidate) => candidate.label.toLowerCase() === match[4].toLowerCase());
    const name = match[5];
    const source = match[6];
    if (match[3].toLowerCase() !== monthName(month).toLowerCase()) {
      check.errors.push(`Line ${index + 1}: this page is for ${monthName(month)}; “${match[3]}” is a different month.`);
    } else if (from < 1 || to > last || to < from) {
      check.errors.push(`Line ${index + 1}: the dates must be inside the month.`);
    } else if (!layer) {
      check.errors.push(`Line ${index + 1}: “${match[4]}” is not one of your layers.`);
    } else if (!SOURCE_WORD.test(source)) {
      check.errors.push(`Line ${index + 1}: write the source as “2 sources”, “1 source”, “computed” or “mine”.`);
    } else {
      rows.push({
        startDate: isoDate(year, month, from),
        endDate: isoDate(year, month, to),
        layerLabel: layer.label,
        name: name.replace(/^★\s*/, ''),
        source: source.toLowerCase(),
      });
      if (/^1 source$/i.test(source)) check.warns.push(`${name} has one source only. Please check the date.`);
      if (layer.sensitive) check.warns.push(`${name} is on a sensitive layer. Posts on it always need your approval.`);
    }
  });
  if (!check.errors.length) check.oks.push(`${rows.length} event${rows.length === 1 ? '' : 's'} read correctly.`);
  return { rows, check };
}

const eventKey = (name: string, start: string) => `${start}|${name.replace(/^★\s*/, '').trim().toLowerCase()}`;

// Which events to hide and which to add so the platform matches the edited page. An agent's event is never edited in
// place: a changed line hides the old one and adds the customer's own version.
export function diffEvents(
  existing: ItemView[],
  rows: EventRow[]
): { create: EventRow[]; hide: ItemView[]; keep: ItemView[] } {
  const wanted = new Set(rows.map((row) => eventKey(row.name, row.startDate)));
  const have = new Set(existing.map((item) => eventKey(item.title, item.startDate ?? '')));
  return {
    create: rows.filter((row) => !have.has(eventKey(row.name, row.startDate))),
    hide: existing.filter((item) => !wanted.has(eventKey(item.title, item.startDate ?? ''))),
    keep: existing.filter((item) => wanted.has(eventKey(item.title, item.startDate ?? ''))),
  };
}

// ───────────── themes, posts, goals ─────────────

export function titledText(title: string, body: string): string {
  return `Title: ${title}\n${body ?? ''}`.trimEnd();
}

export function parseTitled(text: string): { title: string; body: string } {
  const lines = text.split('\n');
  const match = /^Title:\s*(.*)$/.exec(lines[0] ?? '');
  return match ? { title: match[1].trim(), body: lines.slice(1).join('\n').trim() } : { title: '', body: text.trim() };
}

const FIELD = /^(Outcome|Activity|Goal):/i;

export function fieldLine(body: string, key: string): string {
  const match = new RegExp(`^${key}:\\s*(.*)$`, 'im').exec(body);
  return match ? match[1].trim() : '';
}

export function setFieldLine(body: string, key: string, value: string): string {
  const pattern = new RegExp(`^${key}:.*$`, 'im');
  const line = `${key}: ${value}`;
  if (pattern.test(body)) return body.replace(pattern, line);
  return `${line}\n${body}`.trimEnd();
}

export function proseOf(body: string): string {
  return body
    .split('\n')
    .filter((line) => !FIELD.test(line.trim()))
    .join(' ')
    .trim();
}

export const sentenceCount = (prose: string): number => (prose.match(/[^.!?]+[.!?]+/g) ?? []).length;

export function checkTheme(text: string, level: 'month' | 'week'): CheckResult {
  const check = emptyCheck();
  const { title, body } = parseTitled(text);
  if (!title) check.errors.push('Start with a line “Title: …”.');
  const count = sentenceCount(proseOf(body));
  if (count < 2) check.errors.push('Say a little more: two to five sentences.');
  else if (count > 5) check.warns.push('Long for a theme. Four or five sentences is easier to use.');
  else check.oks.push('Length is right.');
  if (level === 'month') {
    if (!/\d/.test(fieldLine(body, 'Outcome')))
      check.errors.push('Add a line “Outcome: …” with a number, for example “40 new patients booked”.');
    else check.oks.push('The outcome has a number I can measure.');
  } else if (!fieldLine(body, 'Goal')) {
    check.errors.push('Add a line “Goal: …” for this week.');
  } else {
    check.oks.push('This week has a goal.');
  }
  return check;
}

export function checkPost(text: string): CheckResult {
  const check = emptyCheck();
  const { title, body } = parseTitled(text);
  if (!title) check.errors.push('Start with a line “Title: …”.');
  if (!body.trim()) check.errors.push('The post has no text yet.');
  if (body.length > POST_LIMIT)
    check.errors.push(`Too long for a caption: ${body.length} of ${POST_LIMIT} characters.`);
  else if (body.trim()) check.oks.push(`${body.length} of ${POST_LIMIT} characters.`);
  if (PROMISE_WORDS.test(body))
    check.errors.push('Do not promise results in health posts. Remove “guaranteed”, “100%”, “cure” and “painless”.');
  else check.oks.push('No risky promises.');
  return check;
}

// goals.md is a compiled view of the month and week theme pages: its lines are read back into those pages.
export function goalsText(monthBody: string, weekBodies: string[]): string {
  return [
    `Month outcome: ${fieldLine(monthBody, 'Outcome')}`,
    `Month activity: ${fieldLine(monthBody, 'Activity')}`,
    ...weekBodies.map((body, index) => `Week ${index + 1}: ${fieldLine(body, 'Goal')}`),
  ].join('\n');
}

export function parseGoals(text: string): { outcome: string; activity: string; weeks: Map<number, string> } {
  const weeks = new Map<number, string>();
  let outcome = '';
  let activity = '';
  for (const raw of text.split('\n')) {
    const line = raw.trim();
    const monthOutcome = /^Month outcome:\s*(.*)$/i.exec(line);
    if (monthOutcome) outcome = monthOutcome[1].trim();
    const monthActivity = /^Month activity:\s*(.*)$/i.exec(line);
    if (monthActivity) activity = monthActivity[1].trim();
    const week = /^Week\s+(\d+):\s*(.*)$/i.exec(line);
    if (week) weeks.set(Number(week[1]), week[2].trim());
  }
  return { outcome, activity, weeks };
}

export function checkGoals(text: string, weekCount: number): CheckResult {
  const check = emptyCheck();
  const goals = parseGoals(text);
  if (!/\d/.test(goals.outcome)) check.errors.push('The month outcome needs a number, for example “40 new patients”.');
  else check.oks.push('The month outcome has a number I can measure.');
  if (!goals.activity) check.warns.push('Add a “Month activity:” line, for example “three posts a week”.');
  for (let week = 1; week <= weekCount; week += 1)
    if (!goals.weeks.get(week)) check.errors.push(`Week ${week} has no goal line.`);
  return check;
}

// ───────────── profile ─────────────

export type ProfileRow = { text: string; confirmed: boolean };

export function profileLine(row: ProfileRow): string {
  return `${row.text} | ${row.confirmed ? 'confirmed' : 'to confirm'}`;
}

export function parseProfile(text: string): { rows: ProfileRow[]; check: CheckResult } {
  const check = emptyCheck();
  const rows: ProfileRow[] = [];
  text.split('\n').forEach((raw, index) => {
    const line = raw.trim();
    if (!line) return;
    const match = /^(.*?)\s*\|\s*(confirmed|to confirm)\s*$/i.exec(line);
    if (!match || !match[1].trim()) {
      check.errors.push(`Line ${index + 1} is not in the form “what I understood | confirmed”.`);
      return;
    }
    rows.push({ text: match[1].trim(), confirmed: match[2].toLowerCase() === 'confirmed' });
  });
  return { rows, check };
}

export function checkProfile(text: string, expectedRows: number): CheckResult {
  const { rows, check } = parseProfile(text);
  if (!expectedRows) {
    check.errors.push(
      'I have nothing for this item yet. Tell me about it in the conversation and I will write it here.'
    );
    return check;
  }
  if (!check.errors.length && rows.length !== expectedRows)
    check.errors.push('Keep one line for each thing I understood. To add something, tell me in the conversation.');
  if (!check.errors.length) check.oks.push('Clear enough for me to use.');
  return check;
}

const PRESENCE_WORDS: Record<string, string> = {
  PRESENT: 'present',
  NOT_PRESENT: 'not present',
  PUBLIC_ONLY: 'public only',
};

export function presenceWord(presence: string): string {
  // NOT_YET_CONNECTABLE is a "present" answer on a platform that cannot be connected yet; it is answered, not missing.
  return (
    PRESENCE_WORDS[presence] ??
    (presence.startsWith('CONNECTED') || presence === 'NEEDS_REPAIR' || presence === 'NOT_YET_CONNECTABLE'
      ? 'present'
      : 'not answered')
  );
}

export function presenceFromWord(word: string): 'PRESENT' | 'NOT_PRESENT' | 'PUBLIC_ONLY' | null {
  const found = Object.entries(PRESENCE_WORDS).find(([, label]) => label === word.trim().toLowerCase());
  return found ? (found[0] as 'PRESENT' | 'NOT_PRESENT' | 'PUBLIC_ONLY') : null;
}

export function parsePresence(text: string): { rows: { label: string; word: string }[]; check: CheckResult } {
  const check = emptyCheck();
  const rows: { label: string; word: string }[] = [];
  text.split('\n').forEach((raw, index) => {
    const line = raw.trim();
    if (!line) return;
    const match = /^(.*?)\s*\|\s*(.+)$/.exec(line);
    if (!match) {
      check.errors.push(`Line ${index + 1} is not in the form “Platform | present”.`);
      return;
    }
    rows.push({ label: match[1].trim(), word: match[2].trim() });
  });
  return { rows, check };
}

export function checkPresence(text: string, labels: string[]): CheckResult {
  const { rows, check } = parsePresence(text);
  const seen = new Set<string>();
  for (const row of rows) {
    if (!labels.some((label) => label.toLowerCase() === row.label.toLowerCase())) {
      check.errors.push(`“${row.label}” is not a platform I know.`);
      continue;
    }
    seen.add(row.label.toLowerCase());
    if (!presenceFromWord(row.word))
      check.errors.push(`${row.label}: answer “present”, “not present” or “public only”.`);
  }
  for (const label of labels) if (!seen.has(label.toLowerCase())) check.errors.push(`${label} needs an answer.`);
  if (!check.errors.length) check.oks.push('Every platform has an answer.');
  return check;
}

// Which Check a page kind uses; result pages are read only and have none.
export function checkKind(kind: PageKind): 'theme' | 'post' | 'goals' | 'profile' | 'events' | 'presence' | 'none' {
  switch (kind) {
    case 'themeMonth':
    case 'themeWeek':
      return 'theme';
    case 'post':
      return 'post';
    case 'goals':
      return 'goals';
    case 'events':
      return 'events';
    case 'platforms':
      return 'presence';
    case 'profile':
      return 'profile';
    default:
      return 'none';
  }
}

// WC197-R018: what an empty page shows, as a sample of the lines it expects. It is a placeholder, so it is never saved.
export function samplePlaceholder(kind: PageKind): string {
  switch (kind) {
    case 'events':
      return 'Sample, replace it with your own:\n25 Dec | Festivals | Christmas | mine';
    case 'themeMonth':
    case 'themeWeek':
      return 'Sample, replace it with your own:\nSmile into the new year\nOutcome: 40 new patients booked\nWinter is here. Festive plans are coming.';
    case 'post':
      return 'Sample, replace it with your own:\nSensitive teeth\nSip warm water before you brush. Book a check-up this week.';
    case 'goals':
      return 'Sample, replace it with your own:\nOutcome: 40 new patients booked\nWeek 1: Reach 500 parents';
    case 'profile':
      return 'Sample, replace it with your own:\nFamily dental clinic in Pune\nOpen Monday to Saturday, 9am to 7pm';
    case 'platforms':
      return 'Sample, replace it with your own:\nInstagram | present\nFacebook | not present';
    default:
      return 'Nothing here yet.';
  }
}
