'use client';

// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R001 to R014, R017, R018
// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R007, R008
// Constitutional basis: C-001, C-002, C-023, C-042, C-063
// The customer workbench of an agent relationship: status counts, the plan table, one text page in the editor, and the
// panel chrome (stage rail and its tools, section row) shown around the platform conversation in the dock.

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useRegisterPanelSlots } from '@/components/conversation/PanelSlots';
import { operationApi, shiftMonth, type LayerView, type OperationFrame } from '@/lib/agent-operation';
import { lockAllPassing, lockPage, runCheck, savePage, type ActionContext } from '@/lib/workbench/actions';
import { fieldLine, isoDate } from '@/lib/workbench/grammar';
import { buildModel, pageById } from '@/lib/workbench/model';
import type { CheckResult, SectionKey, StageNo, WbPage } from '@/lib/workbench/types';
import { PageEditor, HeightSplitter } from './PageEditor';
import { RailTools, SectionRow, StageRail } from './PanelChrome';
import { PlanTable, StatusCounts } from './PlanTable';
import { useWorkbenchData } from './useWorkbenchData';

type Props = {
  relationshipId: string;
  initialFrame: OperationFrame;
  today: string;
  focusItemId?: string | null;
};

const STAGE_TITLES: Record<StageNo, string> = { 1: 'Get to know my business', 2: 'Set my goals', 3: 'Run and improve' };

const stageOfPage = (page: WbPage, current: StageNo): StageNo =>
  page.kind === 'profile' || page.kind === 'platforms'
    ? 1
    : page.kind === 'result'
      ? 3
      : page.kind === 'post' && current === 3
        ? 3
        : 2;

const inStage = (page: WbPage, stage: StageNo): boolean =>
  stage === 1
    ? page.kind === 'profile' || page.kind === 'platforms'
    : stage === 2
      ? ['events', 'themeMonth', 'themeWeek', 'post', 'goals'].includes(page.kind)
      : false;

export function CustomerWorkbench({ relationshipId, initialFrame, today, focusItemId }: Props) {
  const [cursor, setCursor] = useState({ year: Number(today.slice(0, 4)), month: Number(today.slice(5, 7)) });
  const { frame, data, failed, reload } = useWorkbenchData(relationshipId, initialFrame, cursor.year, cursor.month);
  const model = useMemo(
    () => (data ? buildModel({ frame, ...data, year: cursor.year, month: cursor.month, today }) : null),
    [frame, data, cursor, today]
  );
  const [stageChoice, setStageChoice] = useState<StageNo | null>(null);
  const [selected, setSelected] = useState<string | null | undefined>(undefined);
  const [texts, setTexts] = useState<Record<string, string>>({});
  const [editing, setEditing] = useState<Record<string, boolean>>({});
  const [check, setCheck] = useState<{ pageId: string; result: CheckResult } | null>(null);
  const [busy, setBusy] = useState(false);
  const [menu, setMenu] = useState<SectionKey | 'all' | null>(null);
  const [openWeek, setOpenWeek] = useState<number | null>(null);
  const [notice, setNotice] = useState('');
  const main = useRef<HTMLElement>(null);
  const focused = useRef(false);

  const stage: StageNo = !model ? 2 : !model.profileLocked ? 1 : (stageChoice ?? model.stage);
  const selectedId = selected === undefined ? (model?.nextPageId ?? null) : selected;
  const page = model ? pageById(model, selectedId) : null;
  const text = page ? (texts[page.id] ?? page.text) : '';

  const context = useCallback(
    (): ActionContext | null =>
      model && data
        ? {
            relationshipId,
            year: cursor.year,
            month: cursor.month,
            frame,
            model,
            items: [...data.nodes, ...data.events, ...data.posts, ...data.labels, ...data.digests],
          }
        : null,
    [model, data, relationshipId, cursor, frame]
  );

  const open = useCallback(
    (id: string) => {
      if (!model) return;
      const target = pageById(model, id);
      if (!target) return;
      setSelected(id);
      setMenu(null);
      setCheck(null);
      setNotice('');
      setStageChoice((current) => stageOfPage(target, current ?? model.stage));
      if (target.kind === 'themeWeek') setOpenWeek(model.weeks.find((week) => week.themeId === id)?.index ?? null);
      if (target.kind === 'post')
        setOpenWeek(
          model.weeks.find((week) => week.days.some((day) => day.posts.some((entry) => entry.page.id === id)))?.index ??
            null
        );
    },
    [model]
  );

  useEffect(() => {
    if (!focusItemId || focused.current || !model) return;
    focused.current = true;
    const target = model.pages.find((candidate) => candidate.itemIds.includes(focusItemId));
    if (target) open(target.id);
    else setNotice('That item is not in this month. Use the month arrows to find it.');
  }, [focusItemId, model, open]);

  async function refreshAfter(note: string) {
    setNotice(note);
    await reload();
  }

  // After a refused version the page shows what the platform now holds, not the text that was typed against the old one.
  function forgetText(ids: string[]) {
    setTexts((current) => Object.fromEntries(Object.entries(current).filter(([id]) => !ids.includes(id))));
  }

  async function runAction(
    action: () => Promise<{ ok: true; note: string } | { ok: false; message: string; conflict?: true }>,
    target: WbPage
  ) {
    setBusy(true);
    const result = await action();
    setBusy(false);
    if (result.ok) {
      setTexts((current) => {
        const { [target.id]: _removed, ...rest } = current;
        return rest;
      });
      setEditing((current) => ({ ...current, [target.id]: false }));
      setCheck(null);
      await refreshAfter(result.note);
    } else {
      setCheck({ pageId: target.id, result: { errors: [result.message], warns: [], oks: [] } });
      if (result.conflict) {
        forgetText([target.id]);
        setEditing((current) => ({ ...current, [target.id]: false }));
        await reload();
      }
    }
  }

  const approveStage = useCallback(async () => {
    const ctx = context();
    if (!ctx || !model) return;
    setBusy(true);
    const batch = await lockAllPassing(
      model.pages.filter((candidate) => inStage(candidate, stage)),
      texts,
      ctx
    );
    setBusy(false);
    const dropped = batch.conflict && batch.stoppedAt ? [...batch.locked, batch.stoppedAt.page.id] : batch.locked;
    setTexts((current) => Object.fromEntries(Object.entries(current).filter(([id]) => !dropped.includes(id))));
    if (batch.stoppedAt) {
      setSelected(batch.stoppedAt.page.id);
      setCheck({
        pageId: batch.stoppedAt.page.id,
        result: batch.message ? { errors: [batch.message], warns: [], oks: [] } : batch.stoppedAt.check,
      });
      setNotice(
        `Approved and locked ${batch.locked.length}. I stopped on ${batch.stoppedAt.page.title}: please fix it and approve.`
      );
    } else {
      setCheck(null);
      setNotice(
        batch.locked.length
          ? `Approved and locked ${batch.locked.length} item${batch.locked.length === 1 ? '' : 's'}.`
          : 'Nothing was waiting for approval.'
      );
    }
    await reload();
  }, [context, model, stage, texts, reload]);

  const approvePosts = useCallback(async () => {
    const ctx = context();
    if (!ctx || !model) return;
    setBusy(true);
    const batch = await lockAllPassing(
      model.pages.filter((candidate) => candidate.kind === 'post'),
      texts,
      ctx
    );
    setBusy(false);
    setNotice(
      batch.stoppedAt
        ? `Approved ${batch.locked.length} post${batch.locked.length === 1 ? '' : 's'}. I stopped on ${batch.stoppedAt.page.title}.`
        : `Approved ${batch.locked.length} post${batch.locked.length === 1 ? '' : 's'}.`
    );
    if (batch.stoppedAt) {
      const stopped = batch.stoppedAt.page.id;
      setSelected(stopped);
      setCheck({
        pageId: stopped,
        result: batch.message ? { errors: [batch.message], warns: [], oks: [] } : batch.stoppedAt.check,
      });
      if (batch.conflict)
        setTexts((current) => Object.fromEntries(Object.entries(current).filter(([id]) => id !== stopped)));
    }
    await reload();
  }, [context, model, texts, reload]);

  const addEvent = useCallback(
    async (name: string, day: number) => {
      const layer =
        frame.layers.find((candidate) => /local/i.test(candidate.label)) ??
        frame.layers.find((candidate) => candidate.on);
      const created = await operationApi.create(relationshipId, {
        kind: 'EVENT',
        title: name,
        startDate: isoDate(cursor.year, cursor.month, day),
        layer: layer?.layerId,
        route: 'TOOL',
      });
      if (created.ok) {
        setNotice(`Added “${name}” as yours. It is a draft until you approve events.md.`);
        await reload();
        open('events');
      } else {
        setNotice(created.problem.detail ?? 'That did not work. Nothing was changed.');
      }
    },
    [relationshipId, cursor, frame.layers, reload, open]
  );

  const toggleLayer = useCallback(
    async (layer: LayerView) => {
      await operationApi.setLayer(relationshipId, layer.layerId, !layer.on);
      await reload();
    },
    [relationshipId, reload]
  );

  const changeStage = useCallback(
    (next: StageNo) => {
      setStageChoice(next);
      setMenu(null);
      const brief = model?.briefs[next];
      setSelected(brief?.actionPageId ?? null);
      setCheck(null);
    },
    [model]
  );

  const slots = useMemo(() => {
    if (!model) return null;
    const statusRows = [
      { label: 'Events', value: model.counts.events },
      { label: 'Themes', value: model.counts.themes },
      { label: 'Posts', value: model.counts.posts },
      { label: 'Performance', value: model.counts.performance },
      { label: 'Profile', value: model.sections[1][0]?.summary ?? '' },
    ];
    return {
      relationshipId,
      stageTitle: STAGE_TITLES[stage],
      rail: (
        <StageRail
          hints={{ 1: model.briefs[1].now, 2: model.briefs[2].now, 3: model.briefs[3].now }}
          onStage={changeStage}
          profileLocked={model.profileLocked}
          reason={model.unlockedStageReason}
          stage={stage}
        />
      ),
      tools: (
        <RailTools
          brief={model.briefs[stage]}
          canApproveAll={
            stage !== 3 && model.pages.some((candidate) => inStage(candidate, stage) && candidate.state === 'draft')
          }
          onApproveAll={() => void approveStage()}
          onOpen={open}
          openPageId={selectedId}
        />
      ),
      aboveComposer: (
        <SectionRow
          layers={frame.layers}
          menu={menu}
          onAddEvent={(name, day) => void addEvent(name, day)}
          onApprovePosts={() => void approvePosts()}
          onMenu={setMenu}
          onOpen={open}
          onToggleLayer={(layer) => void toggleLayer(layer)}
          pages={model.pages}
          sections={model.sections[stage]}
          selectedId={selectedId}
          statusRows={statusRows}
        />
      ),
    };
  }, [
    model,
    stage,
    selectedId,
    menu,
    frame.layers,
    relationshipId,
    changeStage,
    open,
    approveStage,
    addEvent,
    approvePosts,
    toggleLayer,
  ]);
  useRegisterPanelSlots(slots);

  if (failed && !model) return <p role="alert">The workbench could not be loaded. Nothing was changed; try again.</p>;
  if (!model) return <p aria-busy="true">Loading…</p>;

  const monthPage = pageById(model, 'theme-month');
  const outcome = monthPage ? fieldLine(monthPage.text, 'Outcome') : '';
  const monthEvents =
    model.weeks
      .flatMap((week) => (week.eventsText === '–' ? [] : [week.eventsText]))
      .slice(0, 1)
      .join('') || '–';
  const ctxNow = context();
  const hint =
    page?.kind === 'events' ? 'Edit the lines, then press Check. ? means one source only, ◐ computed, ★ yours.' : null;

  return (
    <main className="wb" data-has-item={page ? 'true' : 'false'} ref={main}>
      <StatusCounts
        counts={model.counts}
        onOpen={(key) => {
          setStageChoice(key === 'perf' ? 3 : 2);
          setMenu(key === 'perf' ? 'perf' : key);
        }}
      />
      <PlanTable
        monthEvents={monthEvents}
        monthGoal={outcome ? outcome.replace(/ booked.*/i, '') : '–'}
        monthLabel={`${model.month.label.slice(0, 3)}-${String(model.month.year).slice(2)}`}
        monthStatus={
          model.pages.filter((candidate) => inStage(candidate, 2)).every((candidate) => candidate.state === 'locked')
            ? 'Ready to run'
            : 'Planning'
        }
        monthThemeTitle={monthPage?.title ?? '–'}
        onOpen={open}
        onShiftMonth={(by) => {
          setCursor((current) => shiftMonth(current.year, current.month, by));
          setSelected(null);
          setOpenWeek(null);
        }}
        onToggleWeek={(index) => setOpenWeek((current) => (current === index ? null : index))}
        openWeek={openWeek}
        selectedId={selectedId}
        weeks={model.weeks}
      />
      {page ? <HeightSplitter container={main} /> : null}
      {notice ? <output className="wb-notice">{notice}</output> : null}
      <PageEditor
        busy={busy}
        check={check && check.pageId === page?.id ? check.result : null}
        editing={Boolean(page && editing[page.id])}
        hint={hint}
        onCheck={() => {
          if (page && ctxNow) setCheck({ pageId: page.id, result: runCheck(page, text, ctxNow) });
        }}
        onLock={() => {
          if (page && ctxNow) void runAction(() => lockPage(page, text, ctxNow), page);
        }}
        onNewVersion={() => page && setEditing((current) => ({ ...current, [page.id]: true }))}
        onSave={() => {
          if (page && ctxNow) void runAction(() => savePage(page, text, ctxNow), page);
        }}
        onText={(value) => page && setTexts((current) => ({ ...current, [page.id]: value }))}
        page={page}
        text={text}
      />
    </main>
  );
}
