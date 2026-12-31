'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2, §6.4 (WC220-R060, WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { Check, Lock } from 'lucide-react';
import Link from 'next/link';
import { type KeyboardEvent, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  type OutputPoint,
  currentPointTarget,
  setActiveTab,
  setPointTarget,
  subscribeConversationActivity,
  subscribeOutputDeclared,
  subscribePointTarget,
} from '@/lib/conversation-events';
import { siteConfig } from '@/config/site';
import { announceStopped } from '@/lib/relationship-stopped';
import { fillCopy, nativeCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import {
  type OutputsResponse,
  type TabFact,
  type TabId,
  findByKind,
  isDeclaration,
  mergeDeclaration,
  parseOutputsResponse,
} from '@/lib/native-conversation/outputs';
import {
  findCarrying,
  goalsAreConfirmed,
  plainFallback,
  readGoals,
  readProfile,
} from '@/lib/native-conversation/panels';
import { invitationView } from '@/lib/native-conversation/google-connection';
import {
  celebrationDue,
  connectablePieceNotConnected,
  connectedPieceIds,
  rememberCelebrated,
  wasCelebrated,
  wasConnecting,
} from '@/lib/native-conversation/connected-pieces';
import { offerTurnKey, readOfferConnection } from '@/lib/native-conversation/connection-offer';
import { readSources, type SourceStatus } from '@/lib/native-conversation/sources';
import type { CardPackage } from '@/lib/native-conversation/packages';
import {
  type HireDefaults,
  type NativeTrialFacts,
  formatDay,
  noTrialFacts,
  readHirePlan,
  readHireStart,
  readTrialStatus,
  readTrialStory,
} from '@/lib/native-conversation/trial';
import { readPlan, readPreview, undrawnFallbacks } from '@/lib/native-conversation/trial-outputs';
import { type OutputDeclaration, type PuzzlePiece, readPuzzle } from '@/lib/puzzle/declaration';
import { pointState } from '@/lib/puzzle/state';
import { ConfirmPlanTurn } from './ConfirmPlanTurn';
import { GoalsPanel } from './GoalsPanel';
import { GoogleInvitation } from './GoogleInvitation';
import { PlanPanel } from './PlanPanel';
import { PreviewPanel } from './PreviewPanel';
import { type LiveUpdate, PuzzleBoard } from './PuzzleBoard';
import { ProfilePanel } from './ProfilePanel';
import { inviteComposer } from './motion';
import { SourcesStrip } from './SourcesStrip';
import { TrialEndPanel } from './TrialEndPanel';
import { useGoogleConnection } from './useGoogleConnection';

type Props = {
  relationshipId: string;
  initial: OutputsResponse;
  locale: string;
  // The relationship is a paid hire: the third tab then opens the delivered operation workspace.
  hired?: boolean;
  // The packages the pricing source has on sale for this agent; the recommendation takes names and prices from here.
  packages?: readonly CardPackage[];
  // The trial and hire facts the Business Platform answered when the page was drawn (trial-status, trial-story, hire-start, hire-plan).
  trial?: NativeTrialFacts;
  // What the hire path needs: the delivered hire page is named by the agent's type, version and route slug.
  hireDefaults?: HireDefaults;
  // Emergency Stop holds the relationship: the page says so in plain words and the trial reads as paused.
  stopped?: boolean;
};

const TABS: readonly TabId[] = ['induct', 'goals', 'operations'];
// A reply that never ends must not leave the brain on the board for ever.
const THINKING_LIMIT_MS = 120_000;
const REFRESH_DELAY_MS = 400;

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

// The event carries {declaration, fallback}; a bare declaration is read too.
export function declarationFrom(payload: unknown): OutputDeclaration | null {
  const candidate = isRecord(payload) && 'declaration' in payload ? payload.declaration : payload;
  return isDeclaration(candidate) ? candidate : null;
}

function tabHint(copy: NativeCopy, id: TabId, tab: TabFact, hired: boolean, approvePlan: boolean): string {
  if (id === 'induct') {
    if (tab.state === 'APPROVED') return copy.hintApproved;
    if (tab.basicsOf) return fillCopy(copy.hintBasics, { done: tab.basicsDone ?? 0, of: tab.basicsOf });
    return tab.state === 'NOT_STARTED' ? copy.hintNotStarted : copy.hintInProgress;
  }
  if (id === 'goals') {
    if (tab.state === 'CONFIRMED') return copy.hintConfirmed;
    if (approvePlan) return copy.hintApprovePlan;
    if (tab.proposed) return fillCopy(copy.hintProposed, { n: tab.proposed });
    return copy.hintNotStarted;
  }
  if (!tab.open) return copy.hintOpensWhenReady;
  return hired ? copy.hintReadyToRun : copy.hintOurProfile;
}

function tabTitle(copy: NativeCopy, id: TabId): string {
  return id === 'induct' ? copy.tabInduct : id === 'goals' ? copy.tabGoals : copy.tabOperations;
}

export function NativeWorkspace({
  relationshipId,
  initial,
  locale,
  hired = false,
  packages,
  trial = noTrialFacts,
  hireDefaults,
  stopped = false,
}: Props) {
  const copy = useMemo(() => nativeCopy(locale), [locale]);
  const [outputs, setOutputs] = useState<OutputDeclaration[]>(initial.outputs);
  const [tabs, setTabs] = useState(initial.tabs);
  const [facts, setFacts] = useState<NativeTrialFacts>(trial);
  // What the agent has read, source by source, when the server says; undefined shows nothing.
  const [sources, setSources] = useState<SourceStatus[] | undefined>(initial.sources);
  const google = useGoogleConnection(!hired);
  const offerConnection = google.offerOnce;
  const [active, setActive] = useState<TabId>('induct');
  const [pointed, setPointed] = useState<OutputPoint | null>(() => currentPointTarget());
  const [thinking, setThinking] = useState(false);
  const [live, setLive] = useState<LiveUpdate | null>(null);
  const outputsRef = useRef(outputs);
  outputsRef.current = outputs;
  const sequence = useRef(0);
  const eventOffers = useRef(0);
  const sawNotConnected = useRef(false);
  const celebrated = useRef(false);
  const refreshTimer = useRef<number | undefined>(undefined);
  const thinkingTimer = useRef<number | undefined>(undefined);
  const tabRefs = useRef<Record<TabId, HTMLButtonElement | null>>({ induct: null, goals: null, operations: null });

  // The tab states are the server's; they are read again after every declaration and every finished turn. So are the trial and
  // hire facts (days left, the story, the hire start, the plan to confirm), each through its own route and never computed here.
  const refresh = useCallback(() => {
    window.clearTimeout(refreshTimer.current);
    refreshTimer.current = window.setTimeout(async () => {
      const base = `/api/relationships/${encodeURIComponent(relationshipId)}`;
      const read = async (path: string): Promise<unknown> => {
        try {
          const response = await fetch(`${base}/${path}`, { cache: 'no-store' });
          return response.ok ? await response.json() : null;
        } catch {
          return null;
        }
      };
      const outputsAnswer = await read('workspace/outputs');
      const parsed = parseOutputsResponse(outputsAnswer);
      if (parsed) {
        setTabs(parsed.tabs);
        if (parsed.sources) setSources(parsed.sources);
        // The server heard the owner ask to connect: the card shows once for that turn and connects nothing.
        if (parsed.offerConnection && parsed.offerTurn) offerConnection(parsed.offerTurn);
        setOutputs((current) => parsed.outputs.reduce((all, next) => mergeDeclaration(all, next), current));
      }
      if (hired) {
        const [start, plan] = await Promise.all([read('hire-start'), read('hire-plan')]);
        // An answer that could not be read keeps what the page has.
        setFacts((current) => ({
          ...current,
          hireStart: readHireStart(start) ?? current.hireStart,
          hirePlan: readHirePlan(plan) ?? current.hirePlan,
        }));
      } else {
        const [status, story] = await Promise.all([read('trial-status'), read('trial-story')]);
        setFacts((current) => ({
          ...current,
          status: readTrialStatus(status) ?? current.status,
          story: readTrialStory(story) ?? current.story,
        }));
      }
    }, REFRESH_DELAY_MS);
  }, [relationshipId, hired, offerConnection]);

  useEffect(
    () =>
      subscribeOutputDeclared((payload) => {
        const declaration = declarationFrom(payload);
        if (readOfferConnection(payload)) {
          eventOffers.current += 1;
          offerConnection(offerTurnKey(payload, declaration?.outputId ?? `event-${eventOffers.current}`));
        }
        if (!declaration) return;
        const before = findByKind(outputsRef.current, declaration.componentKind);
        if (before && before.outputId > declaration.outputId) return;
        setOutputs((current) => mergeDeclaration(current, declaration));
        if (declaration.componentKind === 'PUZZLE') {
          const next = readPuzzle(declaration);
          const previous = before ? readPuzzle(before) : null;
          if (next) {
            sequence.current += 1;
            setLive({
              seq: sequence.current,
              recent: next.recent,
              becameDone: next.phase === 'DONE' && previous?.phase !== 'DONE',
            });
          }
        }
        refresh();
      }),
    [refresh, offerConnection]
  );

  useEffect(
    () =>
      subscribeConversationActivity((activity) => {
        window.clearTimeout(thinkingTimer.current);
        if (activity === 'sent') {
          setThinking(true);
          thinkingTimer.current = window.setTimeout(() => setThinking(false), THINKING_LIMIT_MS);
        } else {
          setThinking(false);
          refresh();
        }
      }),
    [refresh]
  );

  useEffect(() => subscribePointTarget((change) => setPointed(change.target)), []);
  // The dock sends the tab we are on with each turn (R060).
  useEffect(() => {
    setActiveTab(active === 'induct' ? 'INDUCT' : active === 'goals' ? 'GOALS' : 'OPERATIONS');
  }, [active]);
  useEffect(() => () => setActiveTab(null), []);
  // A relationship that is already stopped when the page loads tells the header stop control and the conversation, so neither offers a stop or a send.
  useEffect(() => {
    if (stopped) announceStopped(relationshipId);
  }, [stopped, relationshipId]);
  useEffect(
    () => () => {
      window.clearTimeout(refreshTimer.current);
      window.clearTimeout(thinkingTimer.current);
      setPointTarget(null, 'cleared');
    },
    []
  );

  const point = useCallback(
    (outputId: string, targetId: string, label: string, state?: string) => {
      const same = pointed?.outputId === outputId && pointed.targetId === targetId && pointed.label === label;
      setPointTarget(
        same ? null : { outputId, targetId, label, ...(state ? { state } : {}) },
        same ? 'cleared' : undefined
      );
    },
    [pointed]
  );
  const pointedIn = (declaration: OutputDeclaration | undefined) =>
    declaration && pointed?.outputId === declaration.outputId ? pointed.targetId : null;

  const puzzleDeclaration = findByKind(outputs, 'PUZZLE');
  const puzzle = puzzleDeclaration ? readPuzzle(puzzleDeclaration) : null;
  // A reply can change the pointed tile (seen, then confirmed): the composer's chip reads the state from the pointing, so it is
  // kept current. A reply carries a new output id, so a pointing whose own output has been replaced follows the tile by its id.
  // It changes nothing else and moves nothing on the board.
  const pointedOutputReplaced = !!pointed && !outputs.some((output) => output.outputId === pointed.outputId);
  const pointedPiece =
    puzzle && puzzleDeclaration && pointed && (pointed.outputId === puzzleDeclaration.outputId || pointedOutputReplaced)
      ? puzzle.pieces.find((piece) => piece.pieceId === pointed.targetId)
      : undefined;
  const pointedState = pointedPiece && puzzle ? pointState(pointedPiece.state, puzzle.phase) : undefined;
  useEffect(() => {
    if (pointed && pointedState && pointed.state !== pointedState) setPointTarget({ ...pointed, state: pointedState });
  }, [pointed, pointedState]);
  const goalsDeclaration = findCarrying(outputs, 'goals', 'GOALS');
  const profileDeclaration = findCarrying(outputs, 'dimensions', 'PROFILE');
  const goals = readGoals(goalsDeclaration);
  const profile = readProfile(profileDeclaration);
  const planDeclaration = outputs.find((output) => readPlan(output));
  const plan = readPlan(planDeclaration);
  const previewDeclaration = outputs.find((output) => readPreview(output));
  const preview = readPreview(previewDeclaration);
  const hiredNow = hired || facts.status?.status === 'CONVERTED';
  // The invitation to connect our Google page shows in full in the first hello and the goals tab; elsewhere it is one quiet line.
  const place = active === 'goals' ? 'goals' : active === 'induct' && puzzle?.phase === 'COVER' ? 'hello' : 'elsewhere';
  const inviteView = hiredNow
    ? 'none'
    : invitationView({ state: google.state, dismissed: google.dismissed, asked: google.asked, place });
  const shownSources = sources?.length ? sources : puzzleDeclaration ? readSources(puzzleDeclaration.data.sources) : [];
  // A piece whose declaration says it connects via a source shows "Connected, read-only" once that source is connected; the first time
  // that turns true in a session the piece snaps in with the celebration (reduced motion: the status line only).
  const connectedIds = puzzle ? connectedPieceIds(puzzle.pieces, shownSources, google.state.link === 'connected') : [];
  const connectedKey = connectedIds.join('|');
  const notConnectedYet = puzzle ? connectablePieceNotConnected(puzzle.pieces, shownSources, google.state.link) : false;
  const puzzlePhase = puzzle?.phase;
  // biome-ignore lint/correctness/useExhaustiveDependencies: the facts above are read by their keys
  useEffect(() => {
    if (puzzlePhase === undefined || puzzlePhase === 'COVER' || active !== 'induct') return;
    if (notConnectedYet) sawNotConnected.current = true;
    if (!connectedKey) return;
    const due = celebrationDue({
      connectedNow: true,
      sawNotConnected: sawNotConnected.current,
      connecting: wasConnecting(),
      celebrated: celebrated.current || wasCelebrated(),
    });
    if (!due) return;
    celebrated.current = true;
    rememberCelebrated();
    sequence.current += 1;
    setLive({
      seq: sequence.current,
      recent: { landed: [], found: [], completed: [] },
      becameDone: false,
      connected: connectedKey.split('|'),
    });
  }, [connectedKey, notConnectedYet, puzzlePhase, active]);
  // Goals are confirmed when the server's tab says so, or the GOALS declaration is at stage CONFIRMED, or the plan was confirmed.
  const goalsConfirmed =
    tabs.goals.state === 'CONFIRMED' || goalsAreConfirmed(goals) || facts.hirePlan?.confirmed === true;
  const inductApproved = tabs.induct.state === 'APPROVED';
  const hirePlan = hiredNow && facts.hirePlan?.trialHire ? facts.hirePlan : null;
  // After payment the plan waits for the owner's confirmation turn; until then it is still a proposal (R034).
  const approvePending = hiredNow && !goalsConfirmed && (!!plan || hirePlan !== null);
  const undrawn = undrawnFallbacks(
    outputs,
    (output) => !!(readGoals(output) || readProfile(output) || readPlan(output) || readPreview(output))
  );

  const onKey = (event: KeyboardEvent<HTMLButtonElement>, id: TabId) => {
    const step =
      event.key === 'ArrowRight' || event.key === 'ArrowDown'
        ? 1
        : event.key === 'ArrowLeft' || event.key === 'ArrowUp'
          ? -1
          : 0;
    const edge = event.key === 'Home' ? 0 : event.key === 'End' ? TABS.length - 1 : null;
    if (!step && edge === null) return;
    event.preventDefault();
    const target = edge !== null ? TABS[edge] : TABS[(TABS.indexOf(id) + step + TABS.length) % TABS.length];
    setActive(target);
    tabRefs.current[target]?.focus();
  };

  // The days left and the end date are billing's, read through the Business Platform; an unreadable status says nothing.
  const status = facts.status;
  const trialLine =
    status && !hiredNow && status.status
      ? status.status === 'EXPIRED'
        ? `${copy.trialChip} · ${copy.trialEnded}`
        : status.billingReadable && status.daysLeft !== null
          ? `${copy.trialChip}${stopped ? ` · ${copy.trialPaused}` : ''} · ${status.daysLeft === 1 ? copy.trialLeftOne : fillCopy(copy.trialLeft, { n: status.daysLeft })}${
              status.endsOn ? ` · ${fillCopy(copy.trialEndsOn, { date: formatDay(status.endsOn, locale) })}` : ''
            }`
          : stopped
            ? `${copy.trialChip} · ${copy.trialPaused}`
            : copy.trialChip
      : stopped && !hiredNow
        ? `${copy.trialChip} · ${copy.trialPaused}`
        : null;

  // The confirmation turn after payment: our words go through the conversation, naming the plan by its digest (R034).
  const confirmTurn = hirePlan ? (
    <ConfirmPlanTurn copy={copy} onConfirmed={refresh} plan={hirePlan} relationshipId={relationshipId} />
  ) : null;

  const requirement = (done: boolean, text: string) => (
    <li className={done ? 'ok' : ''} key={text}>
      {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
      <i aria-hidden="true">{done ? '✓' : ''}</i>
      {text}
      <span className="visually-hidden">{done ? copy.hintApproved : copy.hintNotStarted}</span>
    </li>
  );

  function operations() {
    if (!tabs.operations.open) {
      return (
        <section className="nt-card-panel nt-lockp">
          <span aria-hidden="true" className="nt-lk-ic">
            <Lock size={30} />
          </span>
          <h2>{copy.missingTitle}</h2>
          <p className="nt-hint">{copy.missingLead}</p>
          <ul className="nt-req">
            {requirement(inductApproved, copy.missingInduct)}
            {requirement(goalsConfirmed, copy.missingGoals)}
          </ul>
          <p className="nt-hint">{copy.missingFoot}</p>
        </section>
      );
    }
    if (hiredNow) {
      return (
        <section className="nt-card-panel nt-lockp">
          <span aria-hidden="true" className="nt-lk-ic ok">
            <Check size={30} />
          </span>
          <h2>{copy.hintReadyToRun}</h2>
          <p className="nt-hint">{copy.hireLive}</p>
          <Link className="secondary-link" href={`/relationships/${encodeURIComponent(relationshipId)}`}>
            {copy.hireOpen}
          </Link>
        </section>
      );
    }
    const previewPanel =
      preview && previewDeclaration ? (
        <PreviewPanel
          copy={copy}
          data={preview}
          locale={locale}
          onPoint={(itemId, label) => point(previewDeclaration.outputId, itemId, label)}
          pointedId={pointedIn(previewDeclaration)}
        />
      ) : null;
    return (
      <>
        {profile ? (
          <ProfilePanel
            copy={copy}
            data={profile}
            locale={locale}
            onPoint={(targetId, label) => profileDeclaration && point(profileDeclaration.outputId, targetId, label)}
            packages={packages}
            pointedId={pointedIn(profileDeclaration)}
          />
        ) : (
          <section className="nt-card-panel nt-lockp">
            <span aria-hidden="true" className="nt-lk-ic ok">
              <Check size={30} />
            </span>
            <h2>{copy.profileWaitingTitle}</h2>
            <p className="nt-hint">{copy.profileWaitingBody}</p>
            <p className="nt-hint">{copy.profileEmpty}</p>
          </section>
        )}
        {previewPanel}
      </>
    );
  }

  // WC235-R004: a hire that has not yet confirmed its profile and a goal is told, before it writes, what has to happen first.
  const hireNext =
    hiredNow && !goalsConfirmed ? (
      <section className="nt-card-panel nt-lockp">
        <h2>{copy.hireNextTitle}</h2>
        <p className="nt-hint">{copy.hireNextLead}</p>
        <ul className="nt-req">
          {requirement(inductApproved, copy.hireNextProfile)}
          {requirement(goalsConfirmed, copy.hireNextGoal)}
        </ul>
      </section>
    ) : null;

  function induct() {
    if (!puzzleDeclaration)
      return (
        <>
          {hireNext}
          <section className="nt-card-panel nt-start">
            <h2>{copy.startTitle}</h2>
            <p className="nt-hint">{copy.startLine}</p>
            <button className="nt-start-go" onClick={inviteComposer} type="button">
              {copy.startButton}
            </button>
          </section>
        </>
      );
    if (!puzzle) {
      const lines = plainFallback(puzzleDeclaration);
      return (
        <section className="nt-card-panel">
          <h2>{copy.fallbackTitle}</h2>
          {lines.length ? lines.map((line) => <p key={line}>{line}</p>) : <p className="nt-hint">{copy.noPuzzle}</p>}
        </section>
      );
    }
    const approvalReady =
      puzzle.phase === 'OPEN' && puzzle.progress.neededOf > 0 && puzzle.progress.neededDone >= puzzle.progress.neededOf;
    return (
      <PuzzleBoard
        approvalReady={approvalReady}
        connectedIds={new Set(connectedIds)}
        copy={copy}
        data={puzzle}
        live={live}
        onClear={() => setPointTarget(null, 'cleared')}
        onPoint={(piece: PuzzlePiece) =>
          point(puzzleDeclaration.outputId, piece.pieceId, piece.label, pointState(piece.state, puzzle.phase))
        }
        selectedId={pointedIn(puzzleDeclaration)}
        thinking={thinking}
      />
    );
  }

  // Once the puzzle exists the board comes first: no breadcrumb, no title block, and what I can see now goes below it.
  const boardFirst = puzzle !== null;
  const invitation = <GoogleInvitation connection={google} copy={copy} view={inviteView} />;
  const sourcesStrip = (
    <SourcesStrip
      copy={copy}
      googleConnected={google.state.link === 'connected' && !hiredNow}
      locale={locale}
      sources={shownSources}
    />
  );
  const stoppedStrip = stopped ? (
    // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
    <p className="nt-stopped" role="status">
      <b>{copy.stoppedBadge}</b>
      <span>{copy.stoppedLine}</span>
      <a href={`mailto:${siteConfig.contactEmail}`}>{copy.stoppedAsk}</a>
    </p>
  ) : null;

  return (
    <div className={boardFirst ? 'nt-canvas nt-boardfirst' : 'nt-canvas'}>
      {stoppedStrip}
      {boardFirst || !trialLine ? null : (
        <div className="nt-top">
          <span className="nt-trialchip">{trialLine}</span>
        </div>
      )}
      <h1 className="nt-title visually-hidden">{copy.workspaceTitle}</h1>

      <TrialEndPanel
        approvePending={approvePending}
        copy={copy}
        facts={facts}
        hireDefaults={hireDefaults}
        hired={hiredNow}
        locale={locale}
      />

      {boardFirst ? null : (
        <>
          {invitation}
          {sourcesStrip}
        </>
      )}

      <div aria-label={copy.tabsLabel} className="nt-tabs" role="tablist">
        {TABS.map((id, index) => {
          const tab = tabs[id];
          const done = (id === 'induct' && inductApproved) || (id === 'goals' && goalsConfirmed);
          const locked = id === 'operations' && !tab.open;
          return (
            <button
              aria-controls={active === id ? `nt-panel-${id}` : undefined}
              aria-selected={active === id}
              className={`nt-tb${active === id ? ' on' : ''}${done ? ' done' : ''}${locked ? ' lock' : ''}`}
              id={`nt-tab-${id}`}
              key={id}
              onClick={() => setActive(id)}
              onKeyDown={(event) => onKey(event, id)}
              ref={(element) => {
                tabRefs.current[id] = element;
              }}
              role="tab"
              tabIndex={active === id ? 0 : -1}
              type="button"
            >
              <span aria-hidden="true" className="nt-tn">
                {done ? <Check size={18} /> : locked ? <Lock size={16} /> : index + 1}
              </span>
              <span className="nt-tt">
                <b>{tabTitle(copy, id)}</b>
                <small>
                  {tabHint(
                    copy,
                    id,
                    id === 'goals' && goalsConfirmed ? { ...tab, state: 'CONFIRMED' } : tab,
                    hiredNow,
                    approvePending
                  )}
                </small>
              </span>
            </button>
          );
        })}
      </div>

      {pointed ? (
        // The pointed tile shows as a chip in the composer; here it is only announced, so nothing on the page moves.
        <output className="visually-hidden">{fillCopy(copy.pointing, { label: pointed.label })}</output>
      ) : null}

      <div aria-labelledby={`nt-tab-${active}`} className="nt-view" id={`nt-panel-${active}`} role="tabpanel">
        {active === 'induct' ? (
          induct()
        ) : active === 'goals' ? (
          <>
            <GoalsPanel
              canPointPiece={!!puzzleDeclaration}
              confirmed={goalsConfirmed}
              copy={copy}
              data={goals}
              onPoint={(goalId, label) => goalsDeclaration && point(goalsDeclaration.outputId, goalId, label)}
              onPointAt={(goalId, pieceId, label) =>
                pieceId && puzzleDeclaration
                  ? point(puzzleDeclaration.outputId, pieceId, label)
                  : goalsDeclaration && point(goalsDeclaration.outputId, goalId, label)
              }
              pointedId={pointedIn(goalsDeclaration)}
              pointedLabel={pointed?.label ?? null}
            />
            {plan && planDeclaration ? (
              <PlanPanel
                approving={approvePending}
                confirmed={goalsConfirmed || !plan.proposal}
                copy={copy}
                data={plan}
                locale={locale}
                onPoint={(targetId, label) => point(planDeclaration.outputId, targetId, label)}
                packages={packages}
                pointedId={pointedIn(planDeclaration)}
              >
                {hirePlan ? confirmTurn : null}
              </PlanPanel>
            ) : hirePlan && !goalsConfirmed ? (
              <section className="nt-card-panel nt-plan">
                <h2>{copy.planApproveTitle}</h2>
                {hirePlan.goalText ? <p>{hirePlan.goalText}</p> : null}
                {confirmTurn}
              </section>
            ) : null}
          </>
        ) : (
          operations()
        )}
        {undrawn.length ? (
          <section aria-labelledby="nt-more-h" className="nt-card-panel nt-more">
            <h2 id="nt-more-h">{copy.moreTitle}</h2>
            <p className="nt-hint">{copy.moreLead}</p>
            {undrawn.map((entry) => (
              <div key={entry.declaration.outputId}>
                {entry.declaration.title?.text ? <h3>{entry.declaration.title.text}</h3> : null}
                {entry.lines.map((line) => (
                  <p key={line}>{line}</p>
                ))}
              </div>
            ))}
          </section>
        ) : null}
      </div>
      {boardFirst ? (
        <div className="nt-below">
          {trialLine ? <span className="nt-trialchip">{trialLine}</span> : null}
          {invitation}
          {sourcesStrip}
        </div>
      ) : null}
    </div>
  );
}
