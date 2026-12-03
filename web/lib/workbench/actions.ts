'use client';

// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R010, R011, R012, R014
// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R008
// Constitutional basis: C-001, C-002, C-042, C-063
// Check, save and lock for every text page. Each page kind turns its text back into the calls the platform already has
// (edit, approve, accept, hide, create, confirm a label, answer a platform). Nothing is decided here without the customer's
// step: a page is locked only by an explicit Approve & lock after Check passes.

import {
  operationApi,
  problemText,
  type ItemView,
  type OperationFrame,
  type OperationResult,
} from '@/lib/agent-operation';
import {
  checkGoals,
  checkKind,
  checkPost,
  checkPresence,
  checkProfile,
  checkTheme,
  diffEvents,
  emptyCheck,
  parseEvents,
  parseGoals,
  parsePresence,
  parseProfile,
  parseTitled,
  presenceFromWord,
  setFieldLine,
} from './grammar';
import type { CheckResult, WbPage, WorkbenchModel } from './types';

export type ActionContext = {
  relationshipId: string;
  year: number;
  month: number;
  frame: OperationFrame;
  items: ItemView[];
  model: WorkbenchModel;
};

export type ActionResult = { ok: true; note: string } | { ok: false; message: string; conflict?: true };

export const CHANGED_MESSAGE = 'This changed after you opened it. Review the new version and approve again.';

class VersionConflict extends Error {
  constructor() {
    super(CHANGED_MESSAGE);
  }
}

const fail = (message: string): ActionResult => ({ ok: false, message });
const failed = (error: unknown): ActionResult =>
  error instanceof VersionConflict
    ? { ok: false, message: error.message, conflict: true }
    : fail(error instanceof Error ? error.message : 'That did not work. Nothing was changed.');
const done = (note: string): ActionResult => ({ ok: true, note });

export function runCheck(
  page: WbPage,
  text: string,
  ctx: Pick<ActionContext, 'year' | 'month' | 'frame' | 'model'>
): CheckResult {
  switch (checkKind(page.kind)) {
    case 'theme':
      return checkTheme(text, page.kind === 'themeMonth' ? 'month' : 'week');
    case 'post':
      return checkPost(text);
    case 'goals':
      return checkGoals(text, ctx.model.pages.filter((candidate) => candidate.kind === 'themeWeek').length);
    case 'events':
      return parseEvents(text, ctx.year, ctx.month, ctx.frame.layers).check;
    case 'presence':
      return checkPresence(
        text,
        ctx.frame.platforms.map((platform) => platform.label)
      );
    case 'profile':
      return checkProfile(text, page.rows ?? 0);
    default:
      return emptyCheck();
  }
}

const itemOf = (ctx: ActionContext, id: string) => ctx.items.find((item) => item.itemId === id);

async function must<T>(call: Promise<OperationResult<T>>): Promise<T> {
  const result = await call;
  if (!result.ok) {
    if (result.problem.code === 'OPERATION_CONFLICT') throw new VersionConflict();
    throw new Error(problemText(result.problem));
  }
  return result.data;
}

// Edit a plan node or content item when its text changed; returns the item as it now stands.
async function writeItem(ctx: ActionContext, item: ItemView, title: string, body: string): Promise<ItemView> {
  if (title === item.title && body === (item.body ?? '')) return item;
  return must(operationApi.edit(ctx.relationshipId, item.itemId, { title, body, expectedVersion: item.versionNo }));
}

async function applyEvents(ctx: ActionContext, text: string): Promise<void> {
  const { rows } = parseEvents(text, ctx.year, ctx.month, ctx.frame.layers);
  const existing = ctx.items.filter((item) => ['EVENT', 'PLACEHOLDER'].includes(item.kind) && item.state !== 'HIDDEN');
  const { create, hide } = diffEvents(existing, rows);
  for (const item of hide) await must(operationApi.act(ctx.relationshipId, item.itemId, 'hide'));
  for (const row of create) {
    const layer = ctx.frame.layers.find((candidate) => candidate.label === row.layerLabel);
    await must(
      operationApi.create(ctx.relationshipId, {
        kind: 'EVENT',
        title: row.name,
        startDate: row.startDate,
        layer: layer?.layerId,
        route: 'TOOL',
      })
    );
  }
}

async function applyGoals(ctx: ActionContext, text: string): Promise<ItemView[]> {
  const goals = parseGoals(text);
  const weekPages = ctx.model.pages.filter((page) => page.kind === 'themeWeek');
  const touched: ItemView[] = [];
  const monthPage = ctx.model.pages.find((page) => page.kind === 'themeMonth');
  if (monthPage) {
    const item = itemOf(ctx, monthPage.itemIds[0]);
    if (item) {
      let body = setFieldLine(item.body ?? '', 'Outcome', goals.outcome);
      if (goals.activity) body = setFieldLine(body, 'Activity', goals.activity);
      touched.push(await writeItem(ctx, item, item.title, body));
    }
  }
  for (const page of weekPages) {
    const item = itemOf(ctx, page.itemIds[0]);
    const goal = goals.weeks.get((page.week ?? 0) + 1);
    if (item && goal !== undefined)
      touched.push(await writeItem(ctx, item, item.title, setFieldLine(item.body ?? '', 'Goal', goal)));
  }
  return touched;
}

export function canSave(page: WbPage): boolean {
  return !page.readOnly && page.kind !== 'profile' && page.kind !== 'platforms';
}

export async function savePage(page: WbPage, text: string, ctx: ActionContext): Promise<ActionResult> {
  const check = runCheck(page, text, ctx);
  if (check.errors.length) return fail(check.errors[0]);
  try {
    switch (page.kind) {
      case 'themeMonth':
      case 'themeWeek':
      case 'post': {
        const item = itemOf(ctx, page.itemIds[0]);
        if (!item) return fail('That page is no longer here. Reload and try again.');
        const { title, body } = parseTitled(text);
        await writeItem(ctx, item, title, body);
        return done(`Saved a draft of ${page.title}. I keep using the approved version until you approve this one.`);
      }
      case 'events':
        await applyEvents(ctx, text);
        return done('Saved. Your events are on the calendar as yours, and removed lines are hidden.');
      case 'goals':
        await applyGoals(ctx, text);
        return done('Saved the goals into the month and week pages as drafts.');
      default:
        return fail('Use Approve & lock for this page.');
    }
  } catch (error) {
    return failed(error);
  }
}

// Approve & lock: Check first, then write what changed, then the approval the platform already records (who, when, version).
export async function lockPage(page: WbPage, text: string, ctx: ActionContext): Promise<ActionResult> {
  const check = runCheck(page, text, ctx);
  if (check.errors.length) return fail(check.errors[0]);
  try {
    switch (page.kind) {
      case 'themeMonth':
      case 'themeWeek':
      case 'post': {
        const item = itemOf(ctx, page.itemIds[0]);
        if (!item) return fail('That page is no longer here. Reload and try again.');
        const { title, body } = parseTitled(text);
        const written = await writeItem(ctx, item, title, body);
        if (!written.isApproved)
          await must(operationApi.approve(ctx.relationshipId, written.itemId, written.versionNo));
        return done(`Approved and locked: ${page.title}. I use this version from now on.`);
      }
      case 'events': {
        await applyEvents(ctx, text);
        const fresh = await must(operationApi.items(ctx.relationshipId, 'EVENT'));
        for (const item of fresh)
          if (item.state === 'SUGGESTED') await must(operationApi.act(ctx.relationshipId, item.itemId, 'accept'));
        return done('Events approved and locked. I use these events for your themes.');
      }
      case 'goals': {
        const touched = await applyGoals(ctx, text);
        for (const item of touched)
          if (!item.isApproved) await must(operationApi.approve(ctx.relationshipId, item.itemId, item.versionNo));
        return done('Goals approved and locked inside the month and week pages.');
      }
      case 'profile': {
        const { rows } = parseProfile(text);
        for (let index = 0; index < page.itemIds.length; index += 1) {
          const item = itemOf(ctx, page.itemIds[index]);
          if (!item) continue;
          const changed = rows[index].text !== item.title;
          if (item.state !== 'CONFIRMED' || changed)
            await must(
              operationApi.confirmLabel(ctx.relationshipId, item.itemId, changed ? rows[index].text : undefined)
            );
        }
        return done(`Approved and locked: ${page.title}.`);
      }
      case 'platforms': {
        const { rows } = parsePresence(text);
        for (const row of rows) {
          const platform = ctx.frame.platforms.find(
            (candidate) => candidate.label.toLowerCase() === row.label.toLowerCase()
          );
          const answer = presenceFromWord(row.word);
          if (
            platform &&
            answer &&
            (platform.presence === 'UNANSWERED' || presenceWordOf(platform.presence) !== row.word.toLowerCase())
          )
            await must(operationApi.answerPlatform(ctx.relationshipId, platform.platformId, answer));
        }
        return done('Platforms approved and locked.');
      }
      default:
        return fail('That page is read only.');
    }
  } catch (error) {
    return failed(error);
  }
}

function presenceWordOf(presence: string): string {
  return presence === 'PRESENT'
    ? 'present'
    : presence === 'NOT_PRESENT'
      ? 'not present'
      : presence === 'PUBLIC_ONLY'
        ? 'public only'
        : 'not answered';
}

export type BatchResult = {
  locked: string[];
  stoppedAt: { page: WbPage; check: CheckResult } | null;
  message: string | null;
  conflict: boolean;
};

// "Check and approve all my suggestions": lock every draft page of the stage that passes Check, in order, and stop at the
// first one that does not so the customer can fix it.
export async function lockAllPassing(
  pages: WbPage[],
  texts: Record<string, string>,
  ctx: ActionContext
): Promise<BatchResult> {
  const locked: string[] = [];
  for (const page of pages) {
    if (page.state !== 'draft' || page.readOnly) continue;
    const text = texts[page.id] ?? page.text;
    const check = runCheck(page, text, ctx);
    if (check.errors.length) return { locked, stoppedAt: { page, check }, message: null, conflict: false };
    const result = await lockPage(page, text, ctx);
    if (!result.ok)
      return { locked, stoppedAt: { page, check }, message: result.message, conflict: result.conflict === true };
    locked.push(page.id);
  }
  return { locked, stoppedAt: null, message: null, conflict: false };
}
