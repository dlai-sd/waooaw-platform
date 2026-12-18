'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2, §6.4 (WC220-R060, WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { Check, Lock, X } from 'lucide-react';
import Link from 'next/link';
import { type KeyboardEvent, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  type OutputPoint,
  currentPointTarget,
  setPointTarget,
  subscribeConversationActivity,
  subscribeOutputDeclared,
  subscribePointTarget,
} from '@/lib/conversation-events';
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
import { findCarrying, plainFallback, readGoals, readProfile } from '@/lib/native-conversation/panels';
import { type OutputDeclaration, type PuzzlePiece, readPuzzle } from '@/lib/puzzle/declaration';
import { GoalsPanel } from './GoalsPanel';
import { type LiveUpdate, PuzzleBoard } from './PuzzleBoard';
import { ProfilePanel } from './ProfilePanel';

type Props = {
  relationshipId: string;
  initial: OutputsResponse;
  locale: string;
  // The relationship is a paid hire: the third tab then opens the delivered operation workspace.
  hired?: boolean;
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

function tabHint(copy: NativeCopy, id: TabId, tab: TabFact, hired: boolean): string {
  if (id === 'induct') {
    if (tab.state === 'APPROVED') return copy.hintApproved;
    if (tab.basicsOf) return fillCopy(copy.hintBasics, { done: tab.basicsDone ?? 0, of: tab.basicsOf });
    return tab.state === 'NOT_STARTED' ? copy.hintNotStarted : copy.hintInProgress;
  }
  if (id === 'goals') {
    if (tab.state === 'CONFIRMED') return copy.hintConfirmed;
    if (tab.proposed) return fillCopy(copy.hintProposed, { n: tab.proposed });
    return copy.hintNotStarted;
  }
  if (!tab.open) return copy.hintOpensWhenReady;
  return hired ? copy.hintReadyToRun : copy.hintOurProfile;
}

function tabTitle(copy: NativeCopy, id: TabId): string {
  return id === 'induct' ? copy.tabInduct : id === 'goals' ? copy.tabGoals : copy.tabOperations;
}

export function NativeWorkspace({ relationshipId, initial, locale, hired = false }: Props) {
  const copy = useMemo(() => nativeCopy(locale), [locale]);
  const [outputs, setOutputs] = useState<OutputDeclaration[]>(initial.outputs);
  const [tabs, setTabs] = useState(initial.tabs);
  const [trial, setTrial] = useState(initial.trial);
  const [active, setActive] = useState<TabId>('induct');
  const [pointed, setPointed] = useState<OutputPoint | null>(() => currentPointTarget());
  const [thinking, setThinking] = useState(false);
  const [live, setLive] = useState<LiveUpdate | null>(null);
  const outputsRef = useRef(outputs);
  outputsRef.current = outputs;
  const sequence = useRef(0);
  const refreshTimer = useRef<number | undefined>(undefined);
  const thinkingTimer = useRef<number | undefined>(undefined);
  const tabRefs = useRef<Record<TabId, HTMLButtonElement | null>>({ induct: null, goals: null, operations: null });

  // The tab states are the server's; they are read again after every declaration and every finished turn.
  const refresh = useCallback(() => {
    window.clearTimeout(refreshTimer.current);
    refreshTimer.current = window.setTimeout(async () => {
      try {
        const response = await fetch(`/api/relationships/${encodeURIComponent(relationshipId)}/workspace/outputs`, {
          cache: 'no-store',
        });
        if (!response.ok) return;
        const parsed = parseOutputsResponse(await response.json());
        if (!parsed) return;
        setTabs(parsed.tabs);
        if (parsed.trial) setTrial(parsed.trial);
        setOutputs((current) => parsed.outputs.reduce((all, next) => mergeDeclaration(all, next), current));
      } catch {
        // The next event reads again; the page keeps what it has.
      }
    }, REFRESH_DELAY_MS);
  }, [relationshipId]);

  useEffect(
    () =>
      subscribeOutputDeclared((payload) => {
        const declaration = declarationFrom(payload);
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
    [refresh]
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
  useEffect(
    () => () => {
      window.clearTimeout(refreshTimer.current);
      window.clearTimeout(thinkingTimer.current);
      setPointTarget(null, 'cleared');
    },
    []
  );

  const point = useCallback(
    (outputId: string, targetId: string, label: string) => {
      const same = pointed?.outputId === outputId && pointed.targetId === targetId;
      setPointTarget(same ? null : { outputId, targetId, label }, same ? 'cleared' : undefined);
    },
    [pointed]
  );
  const pointedIn = (declaration: OutputDeclaration | undefined) =>
    declaration && pointed?.outputId === declaration.outputId ? pointed.targetId : null;

  const puzzleDeclaration = findByKind(outputs, 'PUZZLE');
  const puzzle = puzzleDeclaration ? readPuzzle(puzzleDeclaration) : null;
  const goalsDeclaration = findCarrying(outputs, 'goals');
  const profileDeclaration = findCarrying(outputs, 'dimensions');
  const goals = readGoals(goalsDeclaration);
  const profile = readProfile(profileDeclaration);
  const goalsConfirmed = tabs.goals.state === 'CONFIRMED';
  const inductApproved = tabs.induct.state === 'APPROVED';

  const onKey = (event: KeyboardEvent<HTMLButtonElement>, id: TabId) => {
    const step = event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : event.key === 'ArrowLeft' || event.key === 'ArrowUp' ? -1 : 0;
    const edge = event.key === 'Home' ? 0 : event.key === 'End' ? TABS.length - 1 : null;
    if (!step && edge === null) return;
    event.preventDefault();
    const target = edge !== null ? TABS[edge] : TABS[(TABS.indexOf(id) + step + TABS.length) % TABS.length];
    setActive(target);
    tabRefs.current[target]?.focus();
  };

  const trialLine = trial
    ? `${copy.trialChip} · ${fillCopy(copy.trialDay, { day: trial.dayOf, days: trial.days })}${trial.daysLeft ? ` · ${fillCopy(copy.trialLeft, { n: trial.daysLeft })}` : ''}`
    : null;

  const requirement = (done: boolean, text: string) => (
    <li className={done ? 'ok' : ''} key={text}>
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
    if (hired) {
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
    if (profile) {
      return (
        <ProfilePanel
          copy={copy}
          data={profile}
          locale={locale}
          onPoint={(targetId, label) => profileDeclaration && point(profileDeclaration.outputId, targetId, label)}
          pointedId={pointedIn(profileDeclaration)}
        />
      );
    }
    return (
      <section className="nt-card-panel nt-lockp">
        <span aria-hidden="true" className="nt-lk-ic ok">
          <Check size={30} />
        </span>
        <h2>{copy.profileWaitingTitle}</h2>
        <p className="nt-hint">{copy.profileWaitingBody}</p>
        <p className="nt-hint">{copy.profileEmpty}</p>
      </section>
    );
  }

  function induct() {
    if (!puzzleDeclaration) return <p className="nt-card-panel nt-hint">{copy.noPuzzle}</p>;
    if (!puzzle) {
      const lines = plainFallback(puzzleDeclaration);
      return (
        <section className="nt-card-panel">
          <h2>{copy.fallbackTitle}</h2>
          {lines.length ? lines.map((line) => <p key={line}>{line}</p>) : <p className="nt-hint">{copy.noPuzzle}</p>}
        </section>
      );
    }
    const approvalReady = puzzle.phase === 'OPEN' && puzzle.progress.neededOf > 0 && puzzle.progress.neededDone >= puzzle.progress.neededOf;
    return (
      <PuzzleBoard
        approvalReady={approvalReady}
        copy={copy}
        data={puzzle}
        live={live}
        onPoint={(piece: PuzzlePiece) => point(puzzleDeclaration.outputId, piece.pieceId, piece.label)}
        selectedId={pointedIn(puzzleDeclaration)}
        thinking={thinking}
      />
    );
  }

  return (
    <div className="nt-canvas">
      <div className="nt-top">
        <nav aria-label={copy.breadcrumbHome} className="nt-crumbs">
          <Link href="/professionals/mine">{copy.breadcrumbAgents}</Link>
          <span aria-hidden="true">/</span>
          <Link href={`/relationships/${encodeURIComponent(relationshipId)}`}>{copy.breadcrumbHome}</Link>
        </nav>
        {trialLine ? <span className="nt-trialchip">{trialLine}</span> : null}
      </div>
      <h1 className="nt-title">{copy.workspaceTitle}</h1>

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
                <small>{tabHint(copy, id, tab, hired)}</small>
              </span>
            </button>
          );
        })}
      </div>

      {pointed ? (
        <div className="nt-pnt" role="status">
          <span>{fillCopy(copy.pointing, { label: pointed.label })}</span>
          <button aria-label={copy.stopPointing} onClick={() => setPointTarget(null, 'cleared')} type="button">
            <X aria-hidden="true" size={16} />
          </button>
        </div>
      ) : null}

      <div aria-labelledby={`nt-tab-${active}`} className="nt-view" id={`nt-panel-${active}`} role="tabpanel">
        {active === 'induct' ? induct() : active === 'goals' ? (
          <GoalsPanel
            confirmed={goalsConfirmed}
            copy={copy}
            data={goals}
            onPoint={(goalId, label) => goalsDeclaration && point(goalsDeclaration.outputId, goalId, label)}
            pointedId={pointedIn(goalsDeclaration)}
          />
        ) : (
          operations()
        )}
      </div>
    </div>
  );
}
