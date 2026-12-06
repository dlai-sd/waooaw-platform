// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002, R003, R004, R008, R009
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R007, R008, R015, R016
// Constitutional basis: C-001, C-002, C-042, C-063
// Builds the workbench model (pages, week rows, counts, sections, the agent's opening for each stage) from the items the
// platform already serves. Pure: the same inputs always give the same model, and every count is computed here once.

import { monthGrid, type ItemView, type OperationFrame } from '@/lib/agent-operation';
import { eventsText, fieldLine, goalsText, presenceWord, profileLine, shortDate, titledText } from './grammar';
import type {
  BusinessRow,
  Brief,
  Counts,
  SectionDef,
  StageNo,
  TuningAction,
  WbPage,
  WeekDay,
  WeekRow,
  WorkbenchModel,
} from './types';

export type ModelInputs = {
  frame: OperationFrame;
  nodes: ItemView[];
  events: ItemView[];
  posts: ItemView[];
  labels: ItemView[];
  digests: ItemView[];
  year: number;
  month: number;
  today: string;
};

export const PROFILE_GROUPS: { id: string; label: string; match: RegExp }[] = [
  { id: 'business', label: 'Business', match: /business|clinic|company|about/i },
  { id: 'platforms', label: 'Platforms', match: /^$/ },
  { id: 'sources', label: 'Sources', match: /source/i },
  { id: 'audience', label: 'Audience', match: /audience|customer|patient|client/i },
  { id: 'brand', label: 'Brand', match: /brand|tone|voice/i },
  { id: 'maturity', label: 'Maturity report', match: /maturity|report|score/i },
];

const WHY: Record<string, string> = {
  events: 'Dates must be right before I build on them.',
  themeMonth: 'The month theme steers everything else.',
  themeWeek: 'Each week needs one clear focus.',
  post: 'Posts go live only after your approval.',
  goals: 'Goals let me report real results.',
  profile: 'I only work from an approved profile.',
  platforms: 'I need to know where your business already is.',
};

const isHidden = (item: ItemView) => item.state === 'HIDDEN';
const byStart = (left: ItemView, right: ItemView) => (left.startDate ?? '').localeCompare(right.startDate ?? '');

export function groupOfLabel(label: ItemView): string {
  const group = typeof label.payload?.group === 'string' ? label.payload.group : 'Business';
  return (
    PROFILE_GROUPS.find((candidate) => candidate.id !== 'platforms' && candidate.match.test(group))?.id ?? 'business'
  );
}

function profilePages(inputs: ModelInputs): WbPage[] {
  const visible = inputs.labels.filter((label) => !isHidden(label));
  return PROFILE_GROUPS.map((group) => {
    if (group.id === 'platforms') {
      const platforms = inputs.frame.platforms;
      return {
        id: 'profile:platforms',
        kind: 'platforms' as const,
        title: 'Platforms',
        file: 'profile-platforms.md',
        text: platforms.map((platform) => `${platform.label} | ${presenceWord(platform.presence)}`).join('\n'),
        state:
          platforms.length > 0 && platforms.every((platform) => platform.presence !== 'UNANSWERED')
            ? ('locked' as const)
            : ('draft' as const),
        version: 1,
        lockedVersion: 1,
        readOnly: false,
        itemIds: [],
        rows: platforms.length,
      };
    }
    const labels = visible.filter((label) => groupOfLabel(label) === group.id);
    const confirmed = labels.length > 0 && labels.every((label) => label.state === 'CONFIRMED');
    const waiting = group.id === 'maturity' && labels.length === 0;
    return {
      id: `profile:${group.id}`,
      kind: 'profile' as const,
      title: group.label,
      file: `profile-${group.id}.md`,
      text: waiting
        ? 'Not ready yet. I write this report after your business and platforms are approved.'
        : labels.map((label) => profileLine({ text: label.title, confirmed: label.state === 'CONFIRMED' })).join('\n'),
      state: waiting ? ('report' as const) : confirmed ? ('locked' as const) : ('draft' as const),
      version: Math.max(1, ...labels.map((label) => label.versionNo)),
      lockedVersion: confirmed ? 1 : 0,
      readOnly: waiting,
      itemIds: labels.map((label) => label.itemId),
      rows: labels.length,
    };
  });
}

function themePage(node: ItemView, kind: 'themeMonth' | 'themeWeek', week?: number): WbPage {
  return {
    id: kind === 'themeMonth' ? 'theme-month' : `theme-week-${(week ?? 0) + 1}`,
    kind,
    title: node.title,
    file: kind === 'themeMonth' ? 'theme-month.md' : `theme-week-${(week ?? 0) + 1}.md`,
    text: titledText(node.title, node.body ?? ''),
    state: node.isApproved ? 'locked' : 'draft',
    version: node.versionNo,
    lockedVersion: node.approvedVersionNo,
    readOnly: false,
    itemIds: [node.itemId],
    channel: node.updatedChannel,
    week,
  };
}

function postPage(post: ItemView): WbPage {
  const date = post.startDate ?? undefined;
  return {
    id: `post:${post.itemId}`,
    kind: 'post',
    title: post.title,
    file: `post-${date ? shortDate(date).replace(' ', '-').toLowerCase() : post.itemId.slice(0, 8)}.md`,
    text: titledText(post.title, post.body ?? ''),
    state: post.isApproved ? 'locked' : 'draft',
    version: post.versionNo,
    lockedVersion: post.approvedVersionNo,
    readOnly: false,
    itemIds: [post.itemId],
    channel: post.updatedChannel,
    date,
  };
}

function digestPage(digests: ItemView[]): WbPage | null {
  const latest = [...digests].sort((left, right) => right.updatedAt.localeCompare(left.updatedAt))[0];
  if (!latest) return null;
  const rows = Array.isArray(latest.payload?.rows) ? (latest.payload.rows as Record<string, unknown>[]) : [];
  const text = rows.length
    ? rows
        .map(
          (row) =>
            `${String(row.skillId ?? '')
              .toLowerCase()
              .replaceAll(
                '_',
                ' '
              )} | was ${String(row.baseline ?? '–')} | now ${String(row.current ?? 'not measured')} | ${String(row.source ?? 'no source yet')}`
        )
        .join('\n')
    : latest.title;
  return {
    id: 'result',
    kind: 'result',
    title: 'Latest result',
    file: 'result-latest.md',
    text,
    state: 'report',
    version: latest.versionNo,
    lockedVersion: latest.versionNo,
    readOnly: true,
    itemIds: [latest.itemId],
  };
}

// WC197-R008: "waiting for a theme" is only true once the business is known. Before that the customer is told what to do.
function weekStatus(
  theme: WbPage | undefined,
  posts: WbPage[],
  context: { profileLocked: boolean; monthThemeExists: boolean }
): { text: string; tone: WeekRow['statusTone'] } {
  if (!context.profileLocked) return { text: 'Complete onboarding', tone: 'sug' };
  if (!theme)
    return { text: context.monthThemeExists ? 'Agent preparing theme' : 'Ask the agent for a theme', tone: 'soft' };
  if (theme.state !== 'locked') return { text: 'Theme to approve', tone: 'sug' };
  if (posts.length === 0) return { text: 'Posts to plan', tone: 'soft' };
  if (posts.some((post) => post.state !== 'locked')) return { text: 'Posts to approve', tone: 'sug' };
  return { text: 'Approved', tone: 'ok' };
}

function nextOf(pages: WbPage[], stage: StageNo): WbPage | null {
  if (stage === 3) return pages.find((page) => page.id === 'result') ?? null;
  const order: ((page: WbPage) => boolean)[] =
    stage === 1
      ? [(page) => page.kind === 'profile' || page.kind === 'platforms']
      : [
          (page) => page.kind === 'events',
          (page) => page.kind === 'themeMonth',
          (page) => page.kind === 'themeWeek',
          (page) => page.kind === 'post',
          (page) => page.kind === 'goals',
        ];
  for (const wanted of order) {
    const found = pages.find((page) => wanted(page) && page.state === 'draft' && !page.readOnly);
    if (found) return found;
  }
  return null;
}

const ratio = (done: number, total: number) => `${done} of ${total}`;

const skillWords = (skillId: string) => {
  const words = skillId.toLowerCase().replaceAll('_', ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
};

const GOAL_STATE_WORDS: Record<string, string> = {
  CONFIRMED: 'goal confirmed',
  PROPOSED: 'goal proposed, waiting for you',
  PENDING_CONFIRMATION: 'waiting for your confirmation',
  NOT_SET: 'goal not set yet',
};

// WC197-R016: the goal sheet is written from the skills the platform holds for this agent, never typed here. A skill
// the customer rejected is listed as not included; anything not listed is not part of the plan.
function goalSheetPage(frame: OperationFrame): WbPage | null {
  const skills = frame.goalSkills ?? [];
  if (skills.length === 0) return null;
  const included = skills.filter((skill) => skill.state !== 'REJECTED');
  const goalActions = skills
    .filter((skill) => skill.state === 'PENDING_CONFIRMATION' || skill.state === 'PROPOSED')
    .map((skill) => ({ skillId: skill.skillId, label: skillWords(skill.skillId) }));
  const excluded = skills.filter((skill) => skill.state === 'REJECTED');
  const lines = [
    'Included in my plan',
    ...(included.length
      ? included.map(
          (skill) => `- ${skillWords(skill.skillId)}: ${GOAL_STATE_WORDS[skill.state] ?? 'goal not set yet'}`
        )
      : ['- Nothing yet. Ask me in the chat to propose goals.']),
    '',
    'Not included',
    ...(excluded.length
      ? excluded.map((skill) => `- ${skillWords(skill.skillId)} (you turned it off)`)
      : ['- Nothing you turned off.']),
    '',
    'Anything not listed here is not part of your plan, and I will not do it.',
  ];
  return {
    id: 'goal-sheet',
    kind: 'sheet',
    title: 'Goal sheet',
    file: 'goal-sheet.md',
    text: lines.join('\n'),
    state: 'report',
    version: 1,
    lockedVersion: 1,
    readOnly: true,
    itemIds: [],
    goalActions,
  };
}

// WC197-R015: what the agent needs to know about the business, checked against what is already given. Matching is on the
// words of the profile lines the agent proposes and the customer confirms; each social platform is its own row.
const BUSINESS_DIMENSIONS: { id: string; label: string; match: RegExp; required: boolean }[] = [
  { id: 'competition', label: 'Competition', match: /compet|rival/i, required: false },
  { id: 'financials', label: 'Financials', match: /financ|turnover|revenue|profit|annual sales/i, required: false },
  { id: 'location', label: 'Business location', match: /location|city|address|area|locality/i, required: true },
  {
    id: 'customers',
    label: 'Prospective customers',
    match: /customer|audience|patient|client|demograph|age group/i,
    required: true,
  },
  {
    id: 'offering',
    label: 'Offering and pricing',
    match: /offering|service|product|price|pricing|fee/i,
    required: true,
  },
  {
    id: 'domain',
    label: 'Domain and specialization',
    match: /domain|special|industry|sector|dental|clinic|salon|school/i,
    required: true,
  },
  {
    id: 'legal',
    label: 'Legal form, PAN and compliance',
    match: /private limited|pvt|opc|llp|proprietor|partnership|\bpan\b|\bgst\b|registration|compliance/i,
    required: true,
  },
  { id: 'website', label: 'Website', match: /website|https?:|www\./i, required: false },
  {
    id: 'frequency',
    label: 'Posting frequency',
    match: /posting|post(s)? (a|per|each)|frequency|per week|a week/i,
    required: false,
  },
  {
    id: 'adbudget',
    label: 'Advertising budget',
    match: /ad budget|advertis|ads\b|boost budget|marketing budget/i,
    required: false,
  },
];

function businessRows(inputs: ModelInputs): BusinessRow[] {
  const lines = inputs.labels.filter((label) => label.state !== 'HIDDEN').map((label) => label.title);
  // A line the customer added starts with its own row's label, so it belongs to that row only; the word match is for
  // the agent's lines and ignores a line that already belongs to another row (a customers line that says "clinic").
  const prefixed = (line: string, label: string) => line.toLowerCase().startsWith(`${label.toLowerCase()}:`);
  const platformLine = (line: string) =>
    inputs.frame.platforms.some((platform) => line.toLowerCase().startsWith(`${platform.label.toLowerCase()} `));
  const owned = (line: string) =>
    platformLine(line) || BUSINESS_DIMENSIONS.some((dimension) => prefixed(line, dimension.label));
  const rows: BusinessRow[] = BUSINESS_DIMENSIONS.map((dimension) => {
    const found =
      lines.find((line) => prefixed(line, dimension.label)) ??
      lines.find((line) => !owned(line) && dimension.match.test(line));
    return {
      id: dimension.id,
      label: dimension.label,
      required: dimension.required,
      given: Boolean(found),
      detail: found ?? '',
      addPrefix: dimension.label,
    };
  });
  for (const platform of inputs.frame.platforms)
    rows.push({
      id: `platform:${platform.platformId}`,
      label: platform.label,
      required: true,
      given: platform.presence !== 'UNANSWERED',
      detail:
        platform.presence === 'UNANSWERED'
          ? ''
          : `${presenceWord(platform.presence)}${platform.accountName ? ` · ${platform.accountName}` : ''}`,
      addPrefix: null,
      platformId: platform.platformId,
    });
  // A platform the business is on also needs its link, how often it posts and what is spent on ads there.
  for (const platform of inputs.frame.platforms) {
    if (presenceWord(platform.presence) !== 'present') continue;
    for (const [suffix, required] of PLATFORM_DETAILS) {
      const prefix = `${platform.label} ${suffix}`;
      const found = lines.find((line) => line.toLowerCase().startsWith(prefix.toLowerCase()));
      rows.push({
        id: `platform:${platform.platformId}:${suffix}`,
        label: prefix,
        required,
        given: Boolean(found),
        detail: found ?? '',
        addPrefix: prefix,
      });
    }
  }
  return rows;
}

const PLATFORM_DETAILS: [string, boolean][] = [
  ['link', true],
  ['posting frequency', false],
  ['ad budget', false],
];

function tuningActions(digests: ItemView[]): TuningAction[] {
  return digests
    .filter((digest) => !['ACCEPTED', 'REJECTED', 'HIDDEN'].includes(digest.state))
    .map((digest) => {
      const changes = Array.isArray(digest.payload?.goalChanges)
        ? (digest.payload.goalChanges as { skillId?: string; target?: string }[]).map(
            (change) => `${skillWords(String(change.skillId ?? ''))}: aim for ${String(change.target ?? '')}`
          )
        : [];
      return { id: digest.itemId, title: digest.title, changes };
    });
}

/** The deterministic "do I have enough" check: names every required item still missing. No model is called. */
export function assessBusiness(rows: BusinessRow[]): { enough: boolean; missing: string[] } {
  const missing = rows.filter((row) => row.required && !row.given).map((row) => row.label);
  return { enough: missing.length === 0, missing };
}

export function buildModel(inputs: ModelInputs): WorkbenchModel {
  const { frame, year, month, today } = inputs;
  const levels = frame.planLevels;
  const monthLevel = levels[0]?.levelId;
  const weekLevel = levels[1]?.levelId;
  const grid = monthGrid(year, month, []);
  const inMonth = (item: ItemView) =>
    (item.startDate ?? '').slice(0, 7) === `${year}-${String(month).padStart(2, '0')}`;

  const nodes = inputs.nodes.filter((node) => !isHidden(node));
  const monthNode =
    nodes
      .filter((node) => node.levelId === monthLevel)
      .sort(byStart)
      .find(inMonth) ?? nodes.find((node) => node.levelId === monthLevel);
  const weekNodes = nodes
    .filter(
      (node) => node.levelId === weekLevel && (!monthNode || !node.parentId || node.parentId === monthNode.itemId)
    )
    .sort(byStart);
  const events = inputs.events
    .filter((event) => !isHidden(event) && ['EVENT', 'PLACEHOLDER'].includes(event.kind))
    .sort(byStart);
  const posts = inputs.posts.filter((post) => !isHidden(post)).sort(byStart);

  const profile = profilePages(inputs);
  const induct = frame.modes.find((entry) => entry.mode.modeId === 'INDUCT');
  const profileLocked = induct ? induct.readiness.state === 'READY' : profile.every((page) => page.state !== 'draft');
  const profileDone = profile.filter((page) => page.state === 'locked').length;
  const eventsPage: WbPage = {
    id: 'events',
    kind: 'events',
    title: 'Events',
    file: 'events.md',
    text: eventsText(events, frame.layers, month),
    state: events.every((event) => event.state !== 'SUGGESTED') ? 'locked' : 'draft',
    version: Math.max(1, ...events.map((event) => event.versionNo)),
    lockedVersion: 1,
    readOnly: false,
    itemIds: events.map((event) => event.itemId),
  };
  const monthPage = monthNode ? themePage(monthNode, 'themeMonth') : null;
  const weekPages = weekNodes.map((node, index) => themePage(node, 'themeWeek', index));
  const postPages = posts.map(postPage);
  const goalsPage: WbPage | null = monthNode
    ? {
        id: 'goals',
        kind: 'goals',
        title: 'Goals',
        file: 'goals.md',
        text: goalsText(
          monthNode.body ?? '',
          weekNodes.map((node) => node.body ?? '')
        ),
        state:
          monthNode.isApproved &&
          weekNodes.every((node) => node.isApproved && fieldLine(node.body ?? '', 'Goal') !== '') &&
          fieldLine(monthNode.body ?? '', 'Outcome') !== ''
            ? 'locked'
            : 'draft',
        version: 1,
        lockedVersion: 1,
        readOnly: false,
        itemIds: [monthNode.itemId, ...weekNodes.map((node) => node.itemId)],
      }
    : null;
  const result = digestPage(inputs.digests);
  const sheet = goalSheetPage(frame);
  const pages = [
    ...profile,
    ...(sheet ? [sheet] : []),
    eventsPage,
    ...(monthPage ? [monthPage] : []),
    ...weekPages,
    ...postPages,
    ...(goalsPage ? [goalsPage] : []),
    ...(result ? [result] : []),
  ];

  const weeks: WeekRow[] = grid.map((row, index) => {
    const from = row[0].date;
    const to = row[6].date;
    const themePageFor =
      weekPages.find((page) => {
        const node = weekNodes[page.week ?? 0];
        return (node.startDate ?? '') >= from && (node.startDate ?? '') <= to;
      }) ?? weekPages[index];
    const weekPosts = postPages.filter((page) => (page.date ?? '') >= from && (page.date ?? '') <= to);
    const status = weekStatus(themePageFor, weekPosts, { profileLocked, monthThemeExists: Boolean(monthPage) });
    const days: WeekDay[] = row.map((cell) => ({
      date: cell.date,
      day: cell.day,
      inMonth: cell.inMonth,
      today: cell.date === today,
      events: events.filter(
        (event) => (event.startDate ?? '') <= cell.date && cell.date <= (event.endDate ?? event.startDate ?? '')
      ),
      posts: weekPosts
        .filter((page) => page.date === cell.date)
        .map((page) => ({ page, locked: page.state === 'locked' })),
    }));
    const names = events.filter(
      (event) =>
        (event.startDate ?? '') <= to &&
        (event.endDate ?? event.startDate ?? '') >= from &&
        !/season/i.test(event.layer ?? '')
    );
    return {
      index,
      from,
      to,
      label: `Week ${index + 1}`,
      themeId: themePageFor?.id ?? null,
      themeTitle: themePageFor?.title ?? '–',
      goal: themePageFor ? fieldLine(weekNodes[themePageFor.week ?? 0].body ?? '', 'Goal') || '–' : '–',
      eventsText: names.length
        ? names
            .slice(0, 2)
            .map((event) => event.title)
            .join(', ') + (names.length > 2 ? ` +${names.length - 2}` : '')
        : '–',
      statusText: status.text,
      statusTone: status.tone,
      days,
    };
  });

  const themePages = [...(monthPage ? [monthPage] : []), ...weekPages];
  const lockedThemes = themePages.filter((page) => page.state === 'locked').length;
  const lockedPosts = postPages.filter((page) => page.state === 'locked').length;
  const digestRows =
    result && Array.isArray(inputs.digests[0]?.payload?.rows)
      ? (inputs.digests[0].payload.rows as { current?: string | null }[])
      : [];
  const measured = digestRows.filter((row) => row.current).length;
  const counts: Counts = {
    events:
      events.length === 0
        ? 'none yet'
        : eventsPage.state === 'locked'
          ? 'approved'
          : `${events.filter((event) => event.state === 'SUGGESTED').length} to accept`,
    themes: themePages.length === 0 ? 'none yet' : `${ratio(lockedThemes, themePages.length)} approved`,
    posts: postPages.length === 0 ? 'none yet' : `${ratio(lockedPosts, postPages.length)} approved`,
    performance: result ? `${ratio(measured, digestRows.length)} measured` : 'none yet',
  };

  const section = (key: SectionDef['key'], label: string, summary: string, ids: string[]): SectionDef => ({
    key,
    label,
    summary,
    pageIds: ids,
  });
  const sections: Record<StageNo, SectionDef[]> = {
    1: [
      section(
        'profile',
        'Your business',
        `${profileDone}/${profile.length}`,
        profile.map((page) => page.id)
      ),
    ],
    2: [
      section('events', 'Events', eventsPage.state === 'locked' ? '✓' : 'draft', ['events']),
      section(
        'themes',
        'Themes',
        themePages.length ? `${lockedThemes}/${themePages.length}` : '',
        themePages.map((page) => page.id)
      ),
      section(
        'posts',
        'Posts',
        postPages.length ? `${lockedPosts}/${postPages.length}` : '',
        postPages.map((page) => page.id)
      ),
      section(
        'goals',
        'Goals',
        goalsPage ? (goalsPage.state === 'locked' ? '✓' : 'draft') : '',
        goalsPage ? ['goals'] : []
      ),
      section('status', 'Status', '', []),
    ],
    3: [
      section(
        'posts',
        'Posts',
        postPages.length ? `${lockedPosts}/${postPages.length}` : '',
        postPages.map((page) => page.id)
      ),
      section('perf', 'Performance', result ? `${measured}/${digestRows.length}` : '', result ? ['result'] : []),
      section('status', 'Status', '', []),
    ],
  };

  const outcome = monthNode ? fieldLine(monthNode.body ?? '', 'Outcome') : '';
  const next1 = nextOf(pages, 1);
  const next2 = nextOf(pages, 2);
  const next3 = nextOf(pages, 3);
  const publishedCount = inputs.events.length >= 0 ? posts.filter((post) => post.state === 'PUBLISHED').length : 0;
  const briefs: Record<StageNo, Brief> = {
    1: {
      goal: profileLocked
        ? 'I know your business well enough to aim at results.'
        : 'I cannot aim at a result until I know your business.',
      plan: profileLocked
        ? `All ${profile.length} items are approved. I only use approved versions.`
        : `${profileDone} of ${profile.length} items approved.`,
      now: next1
        ? `${next1.title} is next. Until all ${profile.length} are approved I post nothing, and I remind you here every day.`
        : 'Change anything any time. I keep working from the approved version until you approve the new one.',
      actionLabel: next1 ? next1.title : null,
      actionPageId: next1?.id ?? null,
    },
    2: {
      goal: outcome || 'Set a month outcome with a number, for example “40 new patients booked”.',
      plan: `Events ${eventsPage.state === 'locked' ? '✓' : 'to approve'} · themes ${counts.themes} · posts ${counts.posts}`,
      now: next2
        ? `Next: ${next2.title}. ${WHY[next2.kind] ?? ''}`.trim()
        : 'Everything is approved. I will run the plan and report results.',
      actionLabel: next2 ? next2.title : null,
      actionPageId: next2?.id ?? null,
    },
    3: {
      goal: outcome
        ? `${outcome}. ${publishedCount} post${publishedCount === 1 ? '' : 's'} published so far.`
        : 'Reach the goal you set.',
      plan: `Posts approved ${counts.posts} · results ${counts.performance}`,
      now: result
        ? 'The latest result is ready. Open it to see what worked.'
        : 'Results appear here after your first posts go out.',
      actionLabel: next3 ? next3.title : null,
      actionPageId: next3?.id ?? null,
    },
  };

  const stage: StageNo = !profileLocked ? 1 : next2 ? 2 : 3;
  return {
    business: businessRows(inputs),
    evidence: {
      lines: inputs.labels.filter((label) => label.state !== 'HIDDEN').map((label) => label.title),
      platforms: inputs.frame.platforms
        .filter((platform) => presenceWord(platform.presence) === 'present')
        .map((platform) => platform.label),
    },
    tuning: tuningActions(inputs.digests),
    stage,
    profileLocked,
    pages,
    weeks,
    counts,
    month: {
      label: new Date(Date.UTC(year, month - 1, 1)).toLocaleDateString('en', {
        month: 'long',
        year: 'numeric',
        timeZone: 'UTC',
      }),
      year,
      month,
    },
    sections,
    briefs,
    nextPageId: (stage === 1 ? next1 : stage === 2 ? next2 : next3)?.id ?? null,
    unlockedStageReason: 'Opens when your business profile is approved.',
  };
}

export const pageById = (model: WorkbenchModel, id: string | null): WbPage | null =>
  id ? (model.pages.find((page) => page.id === id) ?? null) : null;
