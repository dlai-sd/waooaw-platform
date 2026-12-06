// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002 to R012
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R007, R008, R015, R016
// Constitutional basis: C-001, C-002, C-042, C-063

import type { ItemView } from '@/lib/agent-operation';

export type StageNo = 1 | 2 | 3;

export type PageKind =
  | 'profile'
  | 'platforms'
  | 'events'
  | 'themeMonth'
  | 'themeWeek'
  | 'post'
  | 'goals'
  | 'sheet'
  | 'result';

export type PageState = 'draft' | 'locked' | 'report';

export type CheckResult = { errors: string[]; warns: string[]; oks: string[] };

// A text page: the readable form of one or more platform items. The items stay the source of truth.
export type WbPage = {
  id: string;
  kind: PageKind;
  title: string;
  file: string;
  text: string;
  state: PageState;
  version: number;
  lockedVersion: number;
  readOnly: boolean;
  itemIds: string[];
  channel?: 'WEB' | 'WHATSAPP';
  week?: number;
  date?: string;
  // Present for profile groups and platforms: how many lines the page must keep.
  rows?: number;
  // The goal sheet lists the goals waiting for the customer's confirmation.
  goalActions?: GoalAction[];
};

export type SectionKey = 'profile' | 'events' | 'themes' | 'posts' | 'goals' | 'perf' | 'status';

export type WeekRow = {
  index: number;
  from: string;
  to: string;
  label: string;
  themeId: string | null;
  themeTitle: string;
  goal: string;
  eventsText: string;
  statusText: string;
  statusTone: 'ok' | 'sug' | 'rev' | 'soft';
  days: WeekDay[];
};

export type WeekDay = {
  date: string;
  day: number;
  inMonth: boolean;
  today: boolean;
  events: ItemView[];
  posts: { page: WbPage; locked: boolean }[];
};

export type Counts = { events: string; themes: string; posts: string; performance: string };

export type Brief = {
  goal: string;
  plan: string;
  now: string;
  actionLabel: string | null;
  actionPageId: string | null;
};

export type SectionDef = {
  key: SectionKey;
  label: string;
  summary: string;
  pageIds: string[];
};

// One thing the agent needs to know about the business, and whether the customer or the agent has already given it.
// addPrefix is the start of the line the customer adds for this row; null when the row is answered another way (a platform's presence).
export type BusinessRow = {
  id: string;
  label: string;
  required: boolean;
  given: boolean;
  detail: string;
  addPrefix: string | null;
  /** Set on a row of the shared field list; adding or changing the row sends it, so the line answers that field. */
  fieldId?: string;
  /** The line for this field has been confirmed by the customer. */
  confirmed?: boolean;
  /** Why the platform asks for this, and one example answer, in plain words. */
  why?: string;
  example?: string;
  /** Set on a social platform's own row, which the customer answers with present or not present. */
  platformId?: string;
};

export type GoalAction = { skillId: string; label: string };

export type TuningAction = { id: string; title: string; changes: string[] };

// What the maturity preview reads: the customer's business lines and the platforms the business is on.
export type MaturityEvidence = { lines: string[]; platforms: string[] };

export type WorkbenchModel = {
  business: BusinessRow[];
  evidence: MaturityEvidence;
  tuning: TuningAction[];
  stage: StageNo;
  profileLocked: boolean;
  pages: WbPage[];
  weeks: WeekRow[];
  counts: Counts;
  month: { label: string; year: number; month: number };
  sections: Record<StageNo, SectionDef[]>;
  briefs: Record<StageNo, Brief>;
  nextPageId: string | null;
  unlockedStageReason: string;
};
