// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R006, WC205-R009, WC205-R010
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q4
// Constitutional basis: C-001 (Human Override), C-049 (Honest Limitation), C-059
// What the workbench shows about progress is read from records that really exist, never invented. A checkpoint is "approved"
// only when the page that holds its output has been locked by the customer, "waiting" when that page exists and still waits
// for the customer, and "soon" when the platform has no record for that stage yet. "soon" is never lit and never counted.

import type { WbPage } from './types';

export type Approval = 'approved' | 'waiting' | 'soon';
export type StageState = 'done' | 'current' | 'todo';
export type GoalLine = { label: string; state: 'confirmed' | 'waiting' | 'none'; text: string };

/** The goals of the sheet the platform wrote, one line each: "- Label: goal confirmed". */
export function goalsFromSheet(text: string): GoalLine[] {
  const lines = text.split('\n');
  const start = lines.findIndex((line) => line.trim() === 'Included in my plan');
  if (start < 0) return [];
  const goals: GoalLine[] = [];
  for (const line of lines.slice(start + 1)) {
    if (!line.trim()) break;
    const match = /^- (.+?): (.+)$/.exec(line);
    if (!match) continue;
    const words = match[2].toLowerCase();
    goals.push({
      label: match[1],
      text: match[2],
      state: words === 'goal confirmed' ? 'confirmed' : words.includes('waiting') ? 'waiting' : 'none',
    });
  }
  return goals;
}

function approvalOf(pages: WbPage[]): Approval {
  if (pages.length === 0) return 'soon';
  return pages.every((page) => page.state === 'locked') ? 'approved' : 'waiting';
}

/** The eight checkpoints of the monthly rhythm, from the pages that really hold each stage's output. */
export function checkpointApprovals(pages: WbPage[], tuningWaiting: number): Approval[] {
  const of = (kind: WbPage['kind']) => pages.filter((page) => page.kind === kind);
  return [
    approvalOf(of('events')),
    approvalOf(of('themeMonth')),
    approvalOf(of('themeWeek')),
    'soon',
    'soon',
    approvalOf(of('post')),
    'soon',
    tuningWaiting > 0 ? 'waiting' : 'soon',
  ];
}

export type LifecycleInput = {
  named: boolean;
  profileDone: boolean;
  connectedAccounts: number | null;
  goals: GoalLine[];
  pages: WbPage[];
};

/** The seven stages of the lifecycle circle: done, the one I am at, and what is still to come. */
export function lifecycleStates(input: LifecycleInput): StageState[] {
  const weeks = input.pages.filter((page) => page.kind === 'themeWeek');
  const posts = input.pages.filter((page) => page.kind === 'post');
  const done = [
    input.named,
    input.profileDone,
    (input.connectedAccounts ?? 0) > 0,
    input.goals.length > 0 && input.goals.every((goal) => goal.state === 'confirmed'),
    weeks.length > 0 && weeks.every((page) => page.state === 'locked'),
    posts.length > 0 && posts.every((page) => page.state === 'locked'),
    false,
  ];
  const current = done.findIndex((value) => !value);
  return done.map((value, index) => (value ? 'done' : index === current ? 'current' : 'todo'));
}

/** The page a customer opens to review a checkpoint: the first one still waiting, or the first one if all are approved. */
export function checkpointPage(pages: WbPage[], index: number): WbPage | undefined {
  const kind = ({ 0: 'events', 1: 'themeMonth', 2: 'themeWeek', 5: 'post' } as Record<number, WbPage['kind']>)[index];
  if (!kind) return undefined;
  const own = pages.filter((page) => page.kind === kind);
  return own.find((page) => page.state !== 'locked') ?? own[0];
}
