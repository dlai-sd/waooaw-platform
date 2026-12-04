// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002 to R012
// Constitutional basis: C-001, C-002, C-042, C-063

import type { ItemView } from '@/lib/agent-operation';

export type StageNo = 1 | 2 | 3;

export type PageKind = 'profile' | 'platforms' | 'events' | 'themeMonth' | 'themeWeek' | 'post' | 'goals' | 'result';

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

export type WorkbenchModel = {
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
