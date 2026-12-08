'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003, WC205-R004, WC205-R005, WC205-R006
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q1, Q2, Q6, Q8
// Constitutional basis: C-001, C-042, C-049, C-059
// Who am I, in five slides: the professional introduces itself, the customer names it, and the slides explain how we work
// together. The professional speaks as "I" to "you". Progress shown here (the lifecycle circle, the goals, the monthly quest)
// is read from real records; nothing is invented.

import {
  Building2,
  Check,
  CircleCheck,
  Coins,
  Eye,
  FileText,
  Link2,
  MessageSquare,
  Pencil,
  ShieldCheck,
  Sparkles,
  Target,
  User,
  X,
  type LucideIcon,
} from 'lucide-react';
import { useState } from 'react';
import { postConversationNotice } from '@/lib/conversation/notices';
import type { Approval, GoalLine, StageState } from '@/lib/workbench/experience';
import { fill, useExperienceCopy } from '@/lib/workbench/experience-copy';
import { cleanExpertName, FAMILY_NAME, NAME_IDEAS, saveExpert, useExpert } from '@/lib/workbench/expert';
import type { WorkTool } from '@/lib/workbench/tool';
import { ExpertAvatar } from './ExpertIdentity';
import { Chip, ExperienceTabs, FlowArrow, StepArrows } from './ExperienceParts';
import { QuestMap } from './QuestMap';

export type WhoAmIProps = {
  relationshipId: string;
  lifecycle: StageState[];
  goals: GoalLine[];
  approvals: Approval[];
  canOpen: boolean[];
  tune: { hasResult: boolean; suggestions: number; waiting: number };
  onTool: (tool: WorkTool) => void;
  onOpenCheckpoint: (index: number) => void;
};

const STAGE_KEYS = [
  ['stage1', 'stage1Body'],
  ['stage2', 'stage2Body'],
  ['stage3', 'stage3Body'],
  ['stage4', 'stage4Body'],
  ['stage5', 'stage5Body'],
  ['stage6', 'stage6Body'],
  ['stage7', 'stage7Body'],
] as const;
const STAGE_TOOL: WorkTool[] = ['who', 'business', 'business', 'goals', 'goals', 'goals', 'tune'];

function NamingCard({
  relationshipId,
  first,
  onSkip,
  onDone,
  onStart,
}: {
  relationshipId: string;
  first: boolean;
  onSkip: () => void;
  onDone: () => void;
  onStart: () => void;
}) {
  const copy = useExperienceCopy();
  const expert = useExpert();
  const [value, setValue] = useState<string>(expert.name);
  const [error, setError] = useState(false);

  async function choose() {
    const name = cleanExpertName(value);
    if (!name) {
      setError(true);
      return;
    }
    setError(false);
    const saved = await saveExpert(relationshipId, name);
    postConversationNotice({
      kind: first ? 'all' : 'saved',
      text: fill(first ? copy.nameSaved : copy.nameRenamed, { name }),
      action: first ? { label: copy.startBusiness, run: onStart } : undefined,
    });
    if (!saved) postConversationNotice({ kind: 'saved', text: copy.nameNotSaved });
    onDone();
  }

  return (
    <section aria-labelledby="wx-name-title" className="wx-tile wx-hero" data-hero="naming">
      <ExpertAvatar size={76} />
      <div className="wx-hero-text">
        <h2 id="wx-name-title">{copy.nameTitle}</h2>
        <p id="wx-name-help">{fill(copy.nameLead, { family: FAMILY_NAME })}</p>
        <div className="wx-name-row">
          <label className="visually-hidden" htmlFor="wx-name-input">
            {copy.nameLabel}
          </label>
          <input
            aria-describedby="wx-name-help"
            aria-invalid={error}
            autoComplete="off"
            id="wx-name-input"
            maxLength={24}
            onChange={(event) => setValue(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault();
                void choose();
              }
            }}
            value={value}
          />
          <button className="wx-button wx-primary" onClick={() => void choose()} type="button">
            {copy.nameSave}
          </button>
          <button className="wx-button" onClick={onSkip} type="button">
            {copy.nameSkip}
          </button>
        </div>
        {error ? (
          <p className="wx-inline" role="alert">
            {copy.nameError}
          </p>
        ) : null}
        <fieldset aria-label={copy.nameIdeas} className="wx-ideas">
          {NAME_IDEAS.map((idea) => (
            <button className="wx-button wx-small" key={idea} onClick={() => setValue(idea)} type="button">
              {idea}
            </button>
          ))}
        </fieldset>
      </div>
    </section>
  );
}

function Greeting({ name, onClose }: { name: string; onClose: () => void }) {
  const copy = useExperienceCopy();
  return (
    <section aria-labelledby="wx-greet-title" className="wx-tile wx-hero" data-hero="greeting">
      <button aria-label={copy.greetClose} className="wx-close" onClick={onClose} title={copy.greetClose} type="button">
        <X aria-hidden="true" size={18} />
      </button>
      <ExpertAvatar size={76} />
      <div className="wx-hero-text">
        <h2 id="wx-greet-title">{fill(copy.greetTitle, { name })}</h2>
        <p>{copy.greetBody}</p>
        <p className="wx-note">{copy.greetTrial}</p>
        <div className="wx-row-chips">
          <Chip icon={<Sparkles aria-hidden="true" size={14} />} tone="working">
            {copy.professionDefault}
          </Chip>
        </div>
      </div>
    </section>
  );
}

function FlowSlide() {
  const copy = useExperienceCopy();
  const cards: [LucideIcon, string, string][] = [
    [Building2, copy.flow1Title, copy.flow1Body],
    [Target, copy.flow2Title, copy.flow2Body],
    [CircleCheck, copy.flow3Title, copy.flow3Body],
  ];
  return (
    <div>
      <p className="wx-lead">{copy.whoLead}</p>
      <div className="wx-flow">
        {cards.flatMap(([Icon, title, body], index) => [
          <div className="wx-tile wx-card" key={title}>
            <span className="wx-ic">
              <Icon aria-hidden="true" size={20} />
            </span>
            <span aria-hidden="true" className="wx-flow-no">
              {index + 1}
            </span>
            <h3>{title}</h3>
            <p>{body}</p>
          </div>,
          index < cards.length - 1 ? <FlowArrow key={`arrow-${title}`} /> : null,
        ])}
      </div>
      <p className="wx-promise">
        <ShieldCheck aria-hidden="true" size={20} />
        {copy.whoPromise}
      </p>
    </div>
  );
}

function LifecycleSlide({ lifecycle, onStage }: { lifecycle: StageState[]; onStage: (index: number) => void }) {
  const copy = useExperienceCopy();
  const current = Math.max(
    0,
    lifecycle.findIndex((state) => state === 'current')
  );
  const [picked, setPicked] = useState<number | null>(null);
  const selected = picked ?? current;
  const total = STAGE_KEYS.length;
  const W = 640;
  const cx = W / 2;
  const cy = 236;
  const R = 150;
  const nr = 28;
  const at = (index: number, radius: number): [number, number] => {
    const angle = ((-90 + (360 / total) * index) * Math.PI) / 180;
    return [cx + radius * Math.cos(angle), cy + radius * Math.sin(angle)];
  };
  const gap = (nr + 8) / R;
  const stageTitle = copy[STAGE_KEYS[selected][0]];
  const state = lifecycle[selected];
  return (
    <div>
      <p className="wx-lead">{copy.inductionLead}</p>
      <div className="wx-cycle">
        <svg
          aria-label={fill(copy.circleAria, { n: current + 1, title: copy[STAGE_KEYS[current][0]] })}
          className="wx-cycle-svg"
          // biome-ignore lint/a11y/useSemanticElements: an SVG drawing is a group of stages, not a fieldset
          role="group"
          viewBox="0 0 640 480"
        >
          {STAGE_KEYS.map(([key], index) => {
            const a1 = ((-90 + (360 / total) * index) * Math.PI) / 180 + gap;
            const a2 = ((-90 + (360 / total) * (index + 1)) * Math.PI) / 180 - gap;
            const d = `M${cx + R * Math.cos(a1)} ${cy + R * Math.sin(a1)} A${R} ${R} 0 0 1 ${cx + R * Math.cos(a2)} ${cy + R * Math.sin(a2)}`;
            return (
              <path className="wx-arc" data-done={lifecycle[index] === 'done' ? 'true' : 'false'} d={d} key={key} />
            );
          })}
          {STAGE_KEYS.map(([key], index) => {
            const [x, y] = at(index, R);
            const [lx, ly] = at(index, R + nr + 14);
            const anchor = lx > cx + 12 ? 'start' : lx < cx - 12 ? 'end' : 'middle';
            const status = lifecycle[index];
            return (
              <g
                aria-label={`${fill(copy.checkpointN, { n: index + 1, title: copy[key] })}. ${
                  status === 'done' ? copy.stateDone : status === 'current' ? copy.stateHere : copy.stateTodo
                }`}
                aria-pressed={index === selected}
                className="wx-node"
                data-selected={index === selected ? 'true' : 'false'}
                data-state={status}
                key={key}
                onClick={() => setPicked(index)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    setPicked(index);
                  }
                }}
                // biome-ignore lint/a11y/useSemanticElements: an SVG group cannot be a button element
                role="button"
                tabIndex={0}
                transform={`translate(${x} ${y})`}
              >
                <circle className="wx-halo" r={nr + 7} />
                <circle className="wx-disc" r={nr} />
                {status === 'done' ? (
                  <Check aria-hidden="true" className="wx-tick" height={26} width={26} x={-13} y={-13} />
                ) : (
                  <text className="wx-num" textAnchor="middle" y={6}>
                    {index + 1}
                  </text>
                )}
                <text
                  className="wx-label"
                  data-state={status}
                  textAnchor={anchor}
                  x={lx - x}
                  y={ly - y + (Math.abs(lx - cx) <= 12 ? (ly < cy ? -2 : 14) : 5)}
                >
                  {copy[key]}
                </text>
              </g>
            );
          })}
          <text className="wx-name" textAnchor="middle" x={cx} y={cy - 8}>
            {copy.professionDefault}
          </text>
          <text className="wx-sub" textAnchor="middle" x={cx} y={cy + 14}>
            {fill(copy.circleAt, { n: current + 1, total })}
          </text>
          <text className="wx-sub" textAnchor="middle" x={cx} y={cy + 34}>
            {copy.circleAgain}
          </text>
        </svg>
        <div aria-live="polite" className="wx-tile wx-detail">
          <div className="wx-row">
            <h3>{fill(copy.checkpointN, { n: selected + 1, title: stageTitle })}</h3>
            {state === 'done' ? (
              <Chip icon={<Check aria-hidden="true" size={14} />} tone="ok">
                {copy.stateDone}
              </Chip>
            ) : state === 'current' ? (
              <Chip icon={<Sparkles aria-hidden="true" size={14} />} tone="working">
                {copy.stateHere}
              </Chip>
            ) : (
              <Chip tone="idle">{copy.stateTodo}</Chip>
            )}
          </div>
          <p>{copy[STAGE_KEYS[selected][1]]}</p>
          <button className="wx-button wx-primary" onClick={() => onStage(selected)} type="button">
            {selected === current ? copy.takeMeThere : copy.openStage}
          </button>
        </div>
      </div>
    </div>
  );
}

const SKILL_ICONS: LucideIcon[] = [User, FileText, MessageSquare, Eye, Sparkles];

function GoalsSlide({ goals, onOpen }: { goals: GoalLine[]; onOpen: () => void }) {
  const copy = useExperienceCopy();
  const confirmed = goals.filter((goal) => goal.state === 'confirmed').length;
  const nodes = [
    { label: copy.goalsPropose, angle: -90, Icon: Target },
    { label: copy.goalsApprove, angle: 30, Icon: Check },
    { label: copy.goalsAchieve, angle: 150, Icon: Sparkles },
  ];
  const cx = 190;
  const cy = 130;
  const R = 92;
  const nr = 30;
  const point = (angle: number): [number, number] => [
    cx + R * Math.cos((angle * Math.PI) / 180),
    cy + R * Math.sin((angle * Math.PI) / 180),
  ];
  const gap = (nr + 8) / R;
  return (
    <div>
      <p className="wx-lead">{copy.goalsLead}</p>
      <div className="wx-goalboard">
        <div className="wx-tile wx-incl">
          <div className="wx-row">
            <h3>{copy.goalsIncluded}</h3>
            <Chip
              icon={<Check aria-hidden="true" size={14} />}
              tone={goals.length > 0 && confirmed === goals.length ? 'ok' : 'wait'}
            >
              {fill(copy.goalsApproved, { n: confirmed, total: goals.length })}
            </Chip>
          </div>
          <ul className="wx-skills">
            {goals.map((goal, index) => {
              const Icon = SKILL_ICONS[index % SKILL_ICONS.length];
              return (
                <li data-state={goal.state} key={goal.label}>
                  <span className="wx-ic">
                    <Icon aria-hidden="true" size={18} />
                  </span>
                  <div>
                    <b>{goal.label}</b>
                    <span>
                      {goal.state === 'confirmed' ? fill(copy.goalsMine, { goal: goal.text }) : copy.goalsWaiting}
                    </span>
                  </div>
                  {goal.state === 'confirmed' ? (
                    <Chip icon={<Check aria-hidden="true" size={14} />} tone="ok">
                      {copy.goalsApprovedTag}
                    </Chip>
                  ) : (
                    <span className="wx-tag">{copy.goalsNotSet}</span>
                  )}
                </li>
              );
            })}
          </ul>
          <p className="wx-note">{copy.goalsFootnote}</p>
          <button className="wx-button wx-primary" onClick={onOpen} type="button">
            {copy.goalsOpen}
          </button>
        </div>
        <div className="wx-tile wx-goalcycle">
          <svg aria-label={copy.goalsCircleAria} role="img" viewBox="0 0 380 290">
            {nodes.map((node, index) => {
              const next = nodes[(index + 1) % 3];
              const a1 = (node.angle * Math.PI) / 180 + gap;
              const a2 = ((next.angle + (index === 2 ? 360 : 0)) * Math.PI) / 180 - gap;
              return (
                <path
                  className="wx-arc wx-arc-run"
                  d={`M${cx + R * Math.cos(a1)} ${cy + R * Math.sin(a1)} A${R} ${R} 0 0 1 ${cx + R * Math.cos(a2)} ${cy + R * Math.sin(a2)}`}
                  key={node.label}
                />
              );
            })}
            {nodes.map(({ label, angle, Icon }, index) => {
              const [x, y] = point(angle);
              return (
                <g
                  className="wx-node"
                  data-state={index === 1 ? 'current' : 'todo'}
                  key={label}
                  transform={`translate(${x} ${y})`}
                >
                  <circle className="wx-halo" r={nr + 6} />
                  <circle className="wx-disc" r={nr} />
                  <Icon aria-hidden="true" height={28} width={28} x={-14} y={-14} />
                  <text className="wx-label wx-goal-label" textAnchor="middle" y={index === 0 ? -nr - 12 : nr + 24}>
                    {label}
                  </text>
                </g>
              );
            })}
            <text className="wx-name" textAnchor="middle" x={cx} y={cy - 2}>
              {copy.goalsCircleTitle}
            </text>
            <text className="wx-sub" textAnchor="middle" x={cx} y={cy + 18}>
              {copy.goalsCircleSub}
            </text>
          </svg>
        </div>
      </div>
    </div>
  );
}

function TuneSlide({
  approvals,
  canOpen,
  tune,
  onOpenCheckpoint,
  onOpenTune,
}: {
  approvals: Approval[];
  canOpen: boolean[];
  tune: WhoAmIProps['tune'];
  onOpenCheckpoint: (index: number) => void;
  onOpenTune: () => void;
}) {
  const copy = useExperienceCopy();
  return (
    <div>
      <p className="wx-lead">{copy.tuneLead}</p>
      <QuestMap approvals={approvals} canOpen={canOpen} onOpen={onOpenCheckpoint} />
      <div className="wx-grid wx-g3">
        <div className="wx-tile wx-card">
          <h3>{copy.scoreDoing}</h3>
          <p>{tune.hasResult ? copy.tuneOpen : copy.scoreDoingEmpty}</p>
        </div>
        <div className="wx-tile wx-card">
          <h3>{copy.scoreSuggest}</h3>
          <p>{tune.suggestions > 0 ? String(tune.suggestions) : copy.scoreSuggestEmpty}</p>
        </div>
        <div className="wx-tile wx-card">
          <h3>{copy.scoreWaiting}</h3>
          <p>{tune.waiting > 0 ? String(tune.waiting) : copy.scoreWaitingEmpty}</p>
        </div>
      </div>
      <button className="wx-button wx-primary" onClick={onOpenTune} type="button">
        {copy.slideTune}
      </button>
    </div>
  );
}

function PromisesSlide({ onStart }: { onStart: () => void }) {
  const copy = useExperienceCopy();
  const path = [copy.promiseDraft, copy.promiseReview, copy.promiseYes, copy.promiseAct];
  const promises: [LucideIcon, string, string][] = [
    [FileText, copy.promise1Title, copy.promise1Body],
    [Coins, copy.promise2Title, copy.promise2Body],
    [Link2, copy.promise3Title, copy.promise3Body],
    [MessageSquare, copy.promise4Title, copy.promise4Body],
  ];
  return (
    <div>
      <p className="wx-lead">{copy.promisesLead}</p>
      <ol className="wx-path">
        {path.flatMap((step, index) => [
          <li className="wx-pill" data-key={index === path.length - 1 ? 'true' : 'false'} key={step}>
            {step}
          </li>,
          index < path.length - 1 ? <FlowArrow key={`a-${step}`} /> : null,
        ])}
      </ol>
      <p className="wx-note">{copy.promiseNotNow}</p>
      <div className="wx-grid wx-g2">
        {promises.map(([Icon, title, body]) => (
          <div className="wx-tile wx-card" key={title}>
            <span className="wx-ic">
              <Icon aria-hidden="true" size={20} />
            </span>
            <h3>{title}</h3>
            <p>{body}</p>
          </div>
        ))}
      </div>
      <div className="wx-tile wx-stopcard">
        <span className="wx-ic">
          <ShieldCheck aria-hidden="true" size={20} />
        </span>
        <div>
          <h3>{copy.stopTitle}</h3>
          <p>{copy.stopBody}</p>
        </div>
        <span aria-hidden="true" className="wx-miniswitch">
          <i />
        </span>
      </div>
      <p className="wx-note">{copy.reach}</p>
      <button className="wx-button wx-primary" onClick={onStart} type="button">
        {copy.startBusiness}
      </button>
    </div>
  );
}

export function WhoAmISlides({
  relationshipId,
  lifecycle,
  goals,
  approvals,
  canOpen,
  tune,
  onTool,
  onOpenCheckpoint,
}: WhoAmIProps) {
  const copy = useExperienceCopy();
  const { name, named } = useExpert();
  const [slide, setSlide] = useState(0);
  const [skipped, setSkipped] = useState(false);
  const [renaming, setRenaming] = useState(false);
  const [welcome, setWelcome] = useState(true);
  const labels = [copy.slideWho, copy.slideInduction, copy.slideGoals, copy.slideTune, copy.slidePromises];
  const tabs = labels.map((label, index) => ({
    id: String(index),
    label,
    count: String(index + 1),
    tone: index < slide ? ('ok' as const) : undefined,
  }));
  const naming = renaming || (!named && !skipped);
  const hero = naming ? (
    <NamingCard
      first={!named}
      onDone={() => setRenaming(false)}
      onSkip={() => {
        setSkipped(true);
        setRenaming(false);
      }}
      onStart={() => onTool('business')}
      relationshipId={relationshipId}
    />
  ) : named && welcome ? (
    <Greeting name={name} onClose={() => setWelcome(false)} />
  ) : null;

  return (
    <section aria-label={copy.whoTitle} className="wx wx-whoami">
      <header className="wx-ident">
        <div className="wx-ident-who">
          <ExpertAvatar size={52} />
          <div>
            <h1>{copy.whoTitle}</h1>
            <p>{named ? copy.whoSubNamed : copy.whoSubUnnamed}</p>
          </div>
        </div>
        {named ? (
          <button className="wx-button wx-small" onClick={() => setRenaming(true)} type="button">
            <Pencil aria-hidden="true" size={16} />
            {copy.nameRename}
          </button>
        ) : null}
      </header>
      {hero}
      <ExperienceTabs
        current={String(slide)}
        label={copy.stepsLabel}
        onPick={(id) => setSlide(Number(id))}
        tabs={tabs}
      />
      <div className="wx-panel" role="tabpanel">
        {slide === 0 ? <FlowSlide /> : null}
        {slide === 1 ? (
          <LifecycleSlide
            lifecycle={lifecycle}
            onStage={(index) => {
              if (index === 0) setSlide(0);
              else onTool(STAGE_TOOL[index]);
            }}
          />
        ) : null}
        {slide === 2 ? <GoalsSlide goals={goals} onOpen={() => onTool('goals')} /> : null}
        {slide === 3 ? (
          <TuneSlide
            approvals={approvals}
            canOpen={canOpen}
            onOpenCheckpoint={onOpenCheckpoint}
            onOpenTune={() => onTool('tune')}
            tune={tune}
          />
        ) : null}
        {slide === 4 ? <PromisesSlide onStart={() => onTool('business')} /> : null}
      </div>
      <StepArrows index={slide} labels={labels} onGo={setSlide} />
    </section>
  );
}
