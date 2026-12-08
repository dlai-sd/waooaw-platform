'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003, WC205-R005 to R010
// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R001 to R014, R017, R018
// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R007, R008
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R007, R013 to R018
// Constitutional basis: C-001, C-002, C-023, C-042, C-063
// The customer workbench of an agent relationship: status counts, the plan table, one text page in the editor, and the
// panel chrome (stage rail and its tools, section row) shown around the platform conversation in the dock.

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useRegisterPanelSlots } from '@/components/conversation/PanelSlots';
import { operationApi, shiftMonth, type LayerView, type OperationFrame } from '@/lib/agent-operation';
import { lockAllPassing, lockPage, runCheck, savePage, type ActionContext } from '@/lib/workbench/actions';
import { fieldLine, isoDate } from '@/lib/workbench/grammar';
import type { MaturityResult } from '@/lib/workbench/maturity';
import { setWorkTool, useWorkTool, type WorkTool } from '@/lib/workbench/tool';
import { buildModel, pageById } from '@/lib/workbench/model';
import type { CheckResult, SectionKey, StageNo, WbPage } from '@/lib/workbench/types';
import { SocialAccountsSection } from '@/components/connections/SocialAccountsSection';
import { PageEditor, HeightSplitter } from './PageEditor';
import { EditorTabs } from './EditorTabs';
import { RailTools, SectionRow } from './PanelChrome';
import { PlanTable, StatusCounts } from './PlanTable';
import { useConnectedAccounts } from '@/components/connections/useConnectedAccounts';
import { checkpointApprovals, checkpointPage, goalsFromSheet, lifecycleStates } from '@/lib/workbench/experience';
import { loadExpert, useExpert } from '@/lib/workbench/expert';
import { BusinessPanel, GoalsPanel, TunePanel } from './ToolPanels';
import { WhoAmISlides } from './WhoAmISlides';
import { useWorkbenchData } from './useWorkbenchData';

type Props = {
  relationshipId: string;
  initialFrame: OperationFrame;
  today: string;
  focusItemId?: string | null;
};

const TOOL_TITLES: Record<WorkTool, string> = {
  who: 'Who am I',
  business: 'Our Business',
  goals: 'Set My Goals',
  tune: 'Tune my performance',
};
const TOOL_OF_STAGE: Record<StageNo, WorkTool> = { 1: 'business', 2: 'goals', 3: 'tune' };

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
  const [openIds, setOpenIds] = useState<string[]>([]);
  const tool = useWorkTool();
  const [notice, setNotice] = useState('');
  const main = useRef<HTMLElement>(null);
  const focused = useRef(false);
  // WC205-R003: the name the customer gave the professional, shown by the workbench and the conversation alike.
  const expert = useExpert();
  const connectedAccounts = useConnectedAccounts();
  useEffect(() => {
    void loadExpert(relationshipId);
  }, [relationshipId]);

  const toolStage: StageNo | null = tool === 'business' ? 1 : tool === 'goals' ? 2 : tool === 'tune' ? 3 : null;
  const stage: StageNo = !model ? 2 : !model.profileLocked ? 1 : (toolStage ?? stageChoice ?? model.stage);
  const requestedTool: WorkTool = tool ?? (!model ? 'business' : TOOL_OF_STAGE[model.stage]);
  const gated = Boolean(model && !model.profileLocked && (requestedTool === 'goals' || requestedTool === 'tune'));
  const shownTool: WorkTool = gated ? 'business' : requestedTool;
  const previousTool = useRef<WorkTool | null>(null);
  const keepSelection = useRef(false);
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
      const targetStage = stageOfPage(target, stageChoice ?? model.stage);
      setStageChoice(targetStage);
      if (tool !== 'who' && tool !== TOOL_OF_STAGE[targetStage]) {
        keepSelection.current = true;
        setWorkTool(TOOL_OF_STAGE[targetStage]);
      }
      if (target.kind === 'themeWeek') setOpenWeek(model.weeks.find((week) => week.themeId === id)?.index ?? null);
      if (target.kind === 'post')
        setOpenWeek(
          model.weeks.find((week) => week.days.some((day) => day.posts.some((entry) => entry.page.id === id)))?.index ??
            null
        );
    },
    [model, stageChoice, tool]
  );

  useEffect(() => {
    if (!focusItemId || focused.current || !model) return;
    focused.current = true;
    const target = model.pages.find((candidate) => candidate.itemIds.includes(focusItemId));
    if (target) open(target.id);
    else setNotice('That item is not in this month. Use the month arrows to find it.');
  }, [focusItemId, model, open]);

  // The page in the editor is always one of the open files.
  useEffect(() => {
    if (!model || !selectedId || !pageById(model, selectedId)) return;
    setOpenIds((current) => (current.includes(selectedId) ? current : [...current, selectedId]));
  }, [model, selectedId]);

  // The bar and the page agree on the tool. A tool that needs the approved profile falls back to Our Business and says why.
  useEffect(() => {
    if (!model) return;
    if (tool !== shownTool) setWorkTool(shownTool);
    if (gated) setNotice(model.unlockedStageReason);
  }, [model, tool, shownTool, gated]);

  // Choosing another tool opens that tool's own first page, unless a page was just opened on purpose.
  useEffect(() => {
    if (!model) return;
    const before = previousTool.current;
    previousTool.current = shownTool;
    if (before === null || before === shownTool) return;
    if (keepSelection.current) {
      keepSelection.current = false;
      return;
    }
    const first =
      shownTool === 'business'
        ? model.briefs[1].actionPageId
        : shownTool === 'goals'
          ? pageById(model, 'goal-sheet')
            ? 'goal-sheet'
            : model.briefs[2].actionPageId
          : shownTool === 'tune'
            ? model.briefs[3].actionPageId
            : null;
    setSelected(first ?? null);
    setCheck(null);
    setMenu(null);
    setNotice('');
  }, [shownTool, model]);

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

  // WC197-R015: the customer adds a line about their own business; it waits for their approval on the profile page.
  const addDetail = useCallback(
    async (prefix: string, value: string, fieldId?: string): Promise<boolean> => {
      const created = await operationApi.create(relationshipId, {
        kind: 'PROFILE_LABEL',
        title: `${prefix}: ${value}`,
        route: 'TOOL',
        ...(fieldId ? { fieldId } : {}),
      });
      if (!created.ok) {
        setNotice(created.problem.detail ?? 'That did not work. Nothing was changed.');
        return false;
      }
      setNotice(`Saved “${prefix}”. It waits for your approval on the profile page.`);
      await reload();
      return true;
    },
    [relationshipId, reload]
  );

  // WC197-R015: the customer says whether the business is on a platform, with the platform call the Platforms page uses.
  const answerPlatform = useCallback(
    async (platformId: string, answer: 'PRESENT' | 'NOT_PRESENT'): Promise<boolean> => {
      const answered = await operationApi.answerPlatform(relationshipId, platformId, answer);
      if (!answered.ok) {
        setNotice(answered.problem.detail ?? 'That did not work. Nothing was changed.');
        return false;
      }
      setNotice('Noted. You can change it any time on the platforms page.');
      await reload();
      return true;
    },
    [relationshipId, reload]
  );

  // The rating the customer runs is kept, so it is still there after sign-out.
  const saveMaturity = useCallback(
    async (rating: MaturityResult): Promise<void> => {
      const kept = await operationApi.saveMaturity(relationshipId, rating);
      if (!kept.ok) {
        setNotice('The rating is shown here but could not be saved. Run it again to save it.');
        return;
      }
      await reload();
    },
    [relationshipId, reload]
  );

  const approveGoal = useCallback(
    async (skillId: string) => {
      setBusy(true);
      const decided = await operationApi.decideGoal(relationshipId, skillId, true);
      setBusy(false);
      setNotice(
        decided.ok
          ? 'Goal approved. I work toward it from now on.'
          : (decided.problem.detail ?? 'That did not work. Nothing was changed.')
      );
      if (decided.ok) await reload();
    },
    [relationshipId, reload]
  );

  const decideTuning = useCallback(
    async (digestId: string, accept: boolean) => {
      const decided = await operationApi.decideDigest(relationshipId, digestId, accept);
      setNotice(
        decided.ok
          ? accept
            ? 'Approved. I use these changes from now on.'
            : 'Declined. I keep working as before.'
          : (decided.problem.detail ?? 'That did not work. Nothing was changed.')
      );
      if (decided.ok) await reload();
    },
    [relationshipId, reload]
  );

  const toggleLayer = useCallback(
    async (layer: LayerView) => {
      await operationApi.setLayer(relationshipId, layer.layerId, !layer.on);
      await reload();
    },
    [relationshipId, reload]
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
      stageTitle: TOOL_TITLES[shownTool],
      rail: null,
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
    shownTool,
    selectedId,
    menu,
    frame.layers,
    relationshipId,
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

  const tabs = openIds.flatMap((id) => {
    const tabPage = pageById(model, id);
    return tabPage ? [{ id, file: tabPage.file, dirty: texts[id] !== undefined && texts[id] !== tabPage.text }] : [];
  });
  function closeTab(id: string) {
    setOpenIds((current) => current.filter((entry) => entry !== id));
    forgetText([id]);
    setEditing((current) => ({ ...current, [id]: false }));
    if (selectedId === id) {
      setSelected(tabs.filter((tab) => tab.id !== id).at(-1)?.id ?? null);
      setCheck(null);
    }
  }
  const onboard = () => setWorkTool('business');
  const goals = goalsFromSheet(pageById(model, 'goal-sheet')?.text ?? '');
  const approvals = checkpointApprovals(model.pages, model.tuning.length);
  const lifecycle = lifecycleStates({
    named: expert.named,
    profileDone: model.business
      .filter((row) => row.required)
      .every((row) => row.given && !(row.fieldId && !row.confirmed)),
    connectedAccounts,
    goals,
    pages: model.pages,
  });

  return (
    <main className="wb" data-has-item={page ? 'true' : 'false'} data-tool={shownTool} ref={main}>
      {shownTool === 'who' ? (
        <WhoAmISlides
          approvals={approvals}
          canOpen={approvals.map((_, index) => checkpointPage(model.pages, index) !== undefined)}
          goals={goals}
          lifecycle={lifecycle}
          onOpenCheckpoint={(index) => {
            const target = checkpointPage(model.pages, index);
            if (target) open(target.id);
          }}
          onTool={setWorkTool}
          relationshipId={relationshipId}
          tune={{
            hasResult: model.pages.some((candidate) => candidate.kind === 'result'),
            suggestions: model.tuning.length,
            waiting: model.pages.filter(
              (candidate) => candidate.state === 'draft' && !candidate.readOnly && candidate.kind !== 'sheet'
            ).length,
          }}
        />
      ) : shownTool === 'business' ? (
        <>
          <BusinessPanel
            accounts={<SocialAccountsSection journey />}
            connectedAccounts={connectedAccounts}
            evidence={model.evidence}
            onAdd={addDetail}
            onAnswerPlatform={answerPlatform}
            onSaveMaturity={saveMaturity}
            rows={model.business}
            saved={frame.maturity ?? null}
          />
        </>
      ) : shownTool === 'tune' ? (
        <TunePanel
          onDecide={(id, accept) => void decideTuning(id, accept)}
          onOpenPage={open}
          pages={model.pages}
          tuning={model.tuning}
        />
      ) : (
        <GoalsPanel
          calendar={
            <>
              <StatusCounts
                counts={model.counts}
                onOnboard={onboard}
                onOpenPage={open}
                pages={model.pages}
                profileLocked={model.profileLocked}
              />
              <PlanTable
                monthEvents={monthEvents}
                monthGoal={outcome ? outcome.replace(/ booked.*/i, '') : '–'}
                monthLabel={`${model.month.label.slice(0, 3)}-${String(model.month.year).slice(2)}`}
                monthStatus={
                  model.pages
                    .filter((candidate) => inStage(candidate, 2))
                    .every((candidate) => candidate.state === 'locked')
                    ? 'Ready to run'
                    : 'Planning'
                }
                monthThemeTitle={monthPage?.title ?? '–'}
                onOnboard={onboard}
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
            </>
          }
          goals={goals}
          onAdvanced={() => open('goal-sheet')}
        />
      )}
      {page && shownTool !== 'who' ? <HeightSplitter container={main} /> : null}
      {notice ? <output className="wb-notice">{notice}</output> : null}
      <PageEditor
        busy={busy}
        check={check && check.pageId === page?.id ? check.result : null}
        editing={Boolean(page && editing[page.id])}
        hint={hint}
        onApproveGoal={(skillId) => void approveGoal(skillId)}
        tabs={
          <EditorTabs
            activeId={selectedId}
            onClose={closeTab}
            onSelect={(id) => {
              setSelected(id);
              setCheck(null);
            }}
            tabs={tabs}
          />
        }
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
