'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { type CSSProperties, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { type NativeCopy, fillCopy } from '@/lib/native-conversation/copy';
import type { PuzzleData, PuzzlePiece, PuzzleRecent } from '@/lib/puzzle/declaration';
import { type Road, roadsFor } from '@/lib/puzzle/roads';
import { completeCategories, needsReview, pieceKind } from '@/lib/puzzle/state';
import { composerField, flyAnswerCard, inviteComposer, motionAllowed, wait } from './motion';
import { PuzzleBox, ThinkingBrain } from './PuzzleBox';
import { type Fresh, PuzzleSvg } from './PuzzleSvg';

// What the server just said happened. Motion follows these facts only, and a declaration read on load carries none.
// `connected` names the pieces whose source has just turned connected (R067): they snap in like an answer that landed.
export type LiveUpdate = { seq: number; recent: PuzzleRecent; becameDone: boolean; connected?: string[] };

type Motion = {
  held: Map<string, PuzzlePiece>;
  raised: string | null;
  fresh: Map<string, Fresh>;
  found: Set<string>;
  roads: Road[];
  toast: string | null;
  burstCategories: Set<string>;
  burstAll: boolean;
  brain: boolean;
};

const REST = (data: PuzzleData): Motion => ({
  held: new Map(),
  raised: null,
  fresh: new Map(),
  found: new Set(data.recent.found),
  roads: roadsFor(data.recent.found, data.recent.landed, data.links),
  toast: null,
  burstCategories: new Set(),
  burstAll: false,
  brain: false,
});

type BoardProps = {
  data: PuzzleData;
  copy: NativeCopy;
  selectedId: string | null;
  thinking: boolean;
  live: LiveUpdate | null;
  approvalReady: boolean;
  // The pieces whose source is connected, read-only: each shows its plain status line.
  connectedIds?: ReadonlySet<string>;
  onPoint: (piece: PuzzlePiece) => void;
  // Escape lets the pointed piece go.
  onClear?: () => void;
};

// Below this width the board shows one group of pieces at a time, in two columns.
const PHONE_WIDTH = 520;

const allNeededIn = (progress: PuzzleData['progress']) =>
  progress.neededOf > 0 && progress.neededDone >= progress.neededOf;

function OpenBoard({
  data,
  copy,
  selectedId,
  thinking,
  live,
  approvalReady,
  connectedIds,
  onPoint,
  onClear,
}: BoardProps) {
  const [motion, setMotion] = useState<Motion>(() => REST(data));
  const prior = useRef<Map<string, PuzzlePiece>>(new Map(data.pieces.map((piece) => [piece.pieceId, piece])));
  const priorProgress = useRef(data.progress);
  const latest = useRef(data);
  latest.current = data;
  const answers = useRef(0);
  const seen = useRef(live?.seq ?? 0);
  const wrapRef = useRef<HTMLDivElement>(null);
  const [phone, setPhone] = useState(false);
  const [group, setGroup] = useState<string | null>(null);

  useEffect(() => {
    const element = wrapRef.current;
    if (!element || typeof ResizeObserver === 'undefined') return undefined;
    const watch = new ResizeObserver(() => setPhone(element.clientWidth > 0 && element.clientWidth < PHONE_WIDTH));
    watch.observe(element);
    return () => watch.disconnect();
  }, []);

  // A declaration read again with nothing happening (a reload, a tab switch) settles the board without motion.
  useEffect(() => {
    if (!live || live.seq === seen.current)
      setMotion((current) =>
        current.brain || current.fresh.size || current.toast || current.found.size ? current : REST(data)
      );
  }, [data, live]);

  // biome-ignore lint/correctness/useExhaustiveDependencies: a run starts once for each server fact (live.seq) and reads the latest data from the ref
  useLayoutEffect(() => {
    if (!live || live.seq === seen.current) return undefined;
    seen.current = live.seq;
    const current = latest.current;
    const token = { cancelled: false };
    const before = prior.current;
    const byId = new Map(current.pieces.map((piece) => [piece.pieceId, piece]));
    const landed = live.recent.landed.filter((id) => byId.has(id));
    const found = live.recent.found.filter((id) => byId.has(id));
    const connected = (live.connected ?? []).filter((id) => byId.has(id) && !landed.includes(id));
    const roads = roadsFor(found, landed, current.links);
    const completed = completeCategories(current.categories, current.pieces, current.phase);
    const newlyComplete = live.recent.completed.filter((id) => completed.has(id) || id);
    // Every needed piece is confirmed now and was not a moment ago: the business is understood, as when it is approved.
    const understood = live.becameDone || (allNeededIn(current.progress) && !allNeededIn(priorProgress.current));
    const toastFor = (categoryId: string) =>
      fillCopy(copy.toastCategory, {
        category: current.categories.find((category) => category.categoryId === categoryId)?.label ?? categoryId,
      });

    if (!motionAllowed()) {
      setMotion({
        ...REST(current),
        found: new Set(found),
        roads,
        toast: understood ? copy.toastDone : newlyComplete.length ? toastFor(newlyComplete[0]) : null,
      });
      // The colour change is the whole signal; the line is read and then goes.
      const quiet = window.setTimeout(() => setMotion((now) => ({ ...now, toast: null })), 4000);
      return () => window.clearTimeout(quiet);
    }

    // Information given flies in, and a piece that became confirmed snaps tight; a landed answer waits for its card.
    const fresh = new Map<string, Fresh>();
    let order = 0;
    for (const piece of current.pieces) {
      if (landed.includes(piece.pieceId)) continue;
      const old = before.get(piece.pieceId);
      if (!old) continue;
      const given = Boolean(piece.value) && old.value !== piece.value;
      const snap = pieceKind(old.state, current.phase) !== 'ok' && pieceKind(piece.state, current.phase) === 'ok';
      if (given || snap) fresh.set(piece.pieceId, { given, snap: !given, landed: false, delay: order++ * 0.16 });
    }
    // A piece whose source has just been connected lights up, fills and snaps in with the same celebration as a landed answer.
    for (const id of connected) fresh.set(id, { given: false, snap: true, landed: true, delay: order++ * 0.16 });
    const held = new Map<string, PuzzlePiece>();
    for (const id of landed) {
      const old = before.get(id);
      const piece = byId.get(id) as PuzzlePiece;
      held.set(id, old ?? { ...piece, state: 'ASKING', value: '' });
    }
    setMotion({ ...REST(current), found: new Set(), roads: [], held, fresh, raised: null, brain: landed.length > 0 });

    const update = (patch: Partial<Motion>) => {
      if (!token.cancelled) setMotion((now) => ({ ...now, ...patch }));
    };
    (async () => {
      for (const id of landed) {
        update({ raised: id });
        await wait(650);
        if (token.cancelled) return;
        const piece = byId.get(id) as PuzzlePiece;
        const target = document.querySelector(`[data-piece="${CSS.escape(id)}"]`);
        const from = composerField();
        answers.current += 1;
        if (from && target) {
          await flyAnswerCard({
            from,
            to: target,
            number: String(answers.current).padStart(2, '0'),
            label: piece.label,
            text: piece.value,
          });
        }
        if (token.cancelled) return;
        held.delete(id);
        fresh.set(id, { given: false, snap: true, landed: true, delay: 0 });
        update({ held: new Map(held), fresh: new Map(fresh), raised: null });
        await wait(450);
        if (token.cancelled) return;
      }
      if (landed.length || found.length) {
        update({ brain: true });
        await wait(found.length ? 900 : 500);
        if (token.cancelled) return;
      }
      const flying = new Map(fresh);
      found.forEach((id, index) => flying.set(id, { given: true, snap: false, landed: false, delay: index * 0.16 }));
      update({ brain: false, found: new Set(found), roads, fresh: flying });
      if (understood || newlyComplete.length) {
        await wait(600);
        if (token.cancelled) return;
        update({
          burstCategories: understood ? new Set() : new Set(newlyComplete),
          burstAll: understood,
          toast: understood ? copy.toastDone : toastFor(newlyComplete[0]),
        });
        await wait(3200);
        if (token.cancelled) return;
        update({ toast: null, burstCategories: new Set(), burstAll: false });
      }
      await wait(2200);
      update({ fresh: new Map() });
    })();
    return () => {
      token.cancelled = true;
    };
    // The run is keyed on the turn sequence alone: the copy and the live read are taken once, at the start of that turn.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [live?.seq]);

  // After the run has read the previous pieces, the current ones become the previous ones.
  useEffect(() => {
    prior.current = new Map(data.pieces.map((piece) => [piece.pieceId, piece]));
    priorProgress.current = data.progress;
  }, [data]);

  const shown = useMemo(
    () => data.pieces.map((piece) => motion.held.get(piece.pieceId) ?? piece),
    [data.pieces, motion.held]
  );
  const effectiveSelected = motion.raised ?? selectedId;
  const selected = effectiveSelected ? data.pieces.find((piece) => piece.pieceId === effectiveSelected) : undefined;
  const lead = motion.roads[0]?.from;
  const leadPiece = lead ? data.pieces.find((piece) => piece.pieceId === lead) : undefined;
  const showBrain = thinking || motion.brain;

  // A phone shows one group of pieces at a time. The group follows the pointed piece, a piece being landed or a piece just found,
  // so the tile the conversation is about is always on the screen.
  const followId = motion.raised ?? selectedId ?? [...motion.found][0] ?? null;
  const followGroup = followId ? data.pieces.find((piece) => piece.pieceId === followId)?.categoryId : undefined;
  useEffect(() => {
    if (followGroup) setGroup(followGroup);
  }, [followGroup]);
  const activeGroup =
    data.categories.find((category) => category.categoryId === group)?.categoryId ?? data.categories[0]?.categoryId;
  // The chosen group's chip scrolls into view in the swipe row, so a pointed tile's group is never off to the side.
  const groupsRef = useRef<HTMLDivElement>(null);
  // biome-ignore lint/correctness/useExhaustiveDependencies: the chip is brought into view once for each change of group
  useEffect(() => {
    const chip = groupsRef.current?.querySelector('[aria-pressed="true"]');
    chip?.scrollIntoView?.({ inline: 'nearest', block: 'nearest' });
  }, [activeGroup, phone]);
  const drawn = phone ? shown.filter((piece) => piece.categoryId === activeGroup) : shown;
  const groups = data.categories.map((category) => {
    const own = data.pieces.filter((piece) => piece.categoryId === category.categoryId);
    return {
      category,
      total: own.length,
      done: own.filter((piece) => pieceKind(piece.state, data.phase) === 'ok').length,
      review: own.filter((piece) => needsReview(pieceKind(piece.state, data.phase))).length,
    };
  });
  const caption = showBrain ? (
    // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
    <p className="nt-capline" role="status">
      {copy.capThinking}
    </p>
  ) : selected ? (
    // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
    <p className="nt-capline" role="status">
      {fillCopy(copy.capListening, { piece: selected.label })}
    </p>
  ) : leadPiece && motion.found.size ? (
    <section aria-live="polite" className="nt-capline">
      {fillCopy(copy.capFound, { piece: leadPiece.label })}
      <ul>
        {[...motion.found].map((id) => {
          const piece = data.pieces.find((item) => item.pieceId === id);
          const road = motion.roads.find((item) => item.to === id);
          return piece ? (
            <li key={id}>
              <b>{piece.label}</b> · {road?.reason || copy.capFoundDefault}
            </li>
          ) : null;
        })}
      </ul>
    </section>
  ) : (
    <p className="nt-capline hint">{copy.capHint}</p>
  );

  return (
    <>
      {phone ? (
        // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
        <div aria-label={copy.boardGroupsLabel} className="nt-groups" ref={groupsRef} role="group">
          {groups.map(({ category, total, done, review }) => (
            <button
              aria-pressed={category.categoryId === activeGroup}
              className={`nt-grp${review ? ' rev' : ''}`}
              key={category.categoryId}
              onClick={() => setGroup(category.categoryId)}
              style={{ '--h': `var(--color-puzzle-${category.hueIndex})` } as CSSProperties}
              type="button"
            >
              <i />
              <b>{category.label}</b>
              <small>
                {fillCopy(copy.boardGroupCount, { done, total })}
                {review ? (
                  <span className="visually-hidden"> · {fillCopy(copy.boardNeedsReview, { n: review })}</span>
                ) : null}
              </small>
            </button>
          ))}
        </div>
      ) : null}
      <div className={showBrain ? 'nt-wrap thinking' : 'nt-wrap'} ref={wrapRef}>
        {motion.toast ? (
          // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
          <div className="nt-toast" role="status">
            ✓ {motion.toast}
          </div>
        ) : null}
        {showBrain ? <ThinkingBrain copy={copy} line={false} /> : null}
        <PuzzleSvg
          burstAll={motion.burstAll}
          burstCategories={motion.burstCategories}
          compact={phone}
          connectedIds={connectedIds}
          copy={copy}
          data={data}
          foundIds={motion.found}
          fresh={motion.fresh}
          interactive
          onClear={onClear}
          onPoint={onPoint}
          pieces={drawn}
          roads={motion.roads}
          selectedId={effectiveSelected}
        />
        <p className="visually-hidden">
          {fillCopy(copy.progressLabel, { done: data.progress.inPlace, total: data.progress.total })}
        </p>
      </div>
      {caption}
      {data.phase === 'DONE' ? (
        <div className="nt-banner ok">{copy.bannerApproved}</div>
      ) : approvalReady ? (
        <div className="nt-banner">{copy.bannerReady}</div>
      ) : null}
    </>
  );
}

type StageProps = BoardProps & { coverEnabled?: boolean };

// The box until the first note has been read, then the board. The ribbon is cut and the lid opens between the two.
export function PuzzleBoard(props: StageProps) {
  const { data, copy, thinking } = props;
  const [boxShown, setBoxShown] = useState(data.phase === 'COVER');
  const [cutting, setCutting] = useState(false);
  const reading = useRef(data.phase);

  useEffect(() => {
    const before = reading.current;
    reading.current = data.phase;
    if (before !== 'COVER' || data.phase === 'COVER') return undefined;
    if (!motionAllowed()) {
      setBoxShown(false);
      return undefined;
    }
    setBoxShown(true);
    setCutting(true);
    const timer = window.setTimeout(() => {
      setBoxShown(false);
      setCutting(false);
    }, 2500);
    return () => window.clearTimeout(timer);
  }, [data.phase]);

  if (boxShown) {
    return (
      <PuzzleBox copy={copy} cutting={cutting} data={data} onBegin={inviteComposer} thinking={thinking && !cutting} />
    );
  }
  return <OpenBoard {...props} />;
}
